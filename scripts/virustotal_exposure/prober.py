"""
HTTP Probing Engine using CLI httpx or Python urllib fallback.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
import urllib.request
import urllib.error
from pathlib import Path

from .models import NormalizedEndpoint, ProbeResult

logger = logging.getLogger("vt_exposure")


class HTTPProber:
    """Safe, non-destructive HTTP probing engine."""

    def __init__(self, timeout: int = 7, user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BugBounty-VT-Recon/1.0"):
        self.timeout = timeout
        self.user_agent = user_agent
        self.httpx_bin = self._find_httpx()

    def _find_httpx(self) -> str | None:
        """Find httpx binary on system."""
        # 1. Direct path check
        custom_path = Path("/home/OFFA/Tools/httpx")
        if custom_path.exists() and custom_path.is_file():
            return str(custom_path)
        # 2. PATH check
        found = shutil.which("httpx")
        if found:
            return found
        return None

    def probe_batch(self, endpoints: list[NormalizedEndpoint]) -> list[ProbeResult]:
        """Probe a list of endpoints."""
        if not endpoints:
            return []

        if self.httpx_bin:
            logger.info(f"Probing {len(endpoints)} endpoints using httpx ({self.httpx_bin})...")
            return self._probe_with_httpx(endpoints)
        else:
            logger.info(f"httpx not found, falling back to python urllib for {len(endpoints)} endpoints...")
            return self._probe_with_urllib(endpoints)

    def _probe_with_httpx(self, endpoints: list[NormalizedEndpoint]) -> list[ProbeResult]:
        """Probe using httpx binary with JSON output."""
        url_map = {ep.url: ep for ep in endpoints}
        urls = list(url_map.keys())

        with tempfile.NamedTemporaryFile(mode="w+", delete=False, suffix=".txt") as tmp_in:
            tmp_in.write("\n".join(urls) + "\n")
            tmp_in_path = tmp_in.name

        cmd = [
            self.httpx_bin,
            "-l", tmp_in_path,
            "-sc", "-title", "-tech-detect", "-server", "-cl", "-location", "-json",
            "-timeout", str(self.timeout),
            "-silent",
            "-no-color",
            "-H", f"User-Agent: {self.user_agent}"
        ]

        results_by_url: dict[str, ProbeResult] = {}

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout * len(endpoints) + 30)
            for line in res.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    raw_url = data.get("input") or data.get("url") or ""
                    # find matching ep
                    ep = url_map.get(raw_url) or url_map.get(raw_url.rstrip("/"))
                    if not ep:
                        # try matching host/url
                        for u, item in url_map.items():
                            if u in raw_url or raw_url in u:
                                ep = item
                                break

                    if ep:
                        techs = data.get("tech") or []
                        if isinstance(techs, str):
                            techs = [techs]

                        probe = ProbeResult(
                            endpoint=ep,
                            status_code=data.get("status_code", 0),
                            title=data.get("title", "").strip(),
                            content_type=data.get("content_type", ""),
                            server=data.get("webserver", "") or data.get("server", ""),
                            technologies=techs,
                            redirect_location=data.get("location", ""),
                            response_size=data.get("content_length", 0) or len(data.get("body", "") or ""),
                            is_live=True
                        )
                        results_by_url[ep.url] = probe
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logger.warning(f"httpx execution failed: {e}")

        # Clean temp file
        Path(tmp_in_path).unlink(missing_ok=True)

        # For any endpoints that httpx didn't return (timed out or unreachable)
        results = []
        for ep in endpoints:
            if ep.url in results_by_url:
                results.append(results_by_url[ep.url])
            else:
                results.append(ProbeResult(endpoint=ep, is_live=False, error="Unreachable or connection refused"))

        return results

    def _probe_with_urllib(self, endpoints: list[NormalizedEndpoint]) -> list[ProbeResult]:
        """Fallback Python urllib prober."""
        results = []
        for ep in endpoints:
            req = urllib.request.Request(ep.url, headers={"User-Agent": self.user_agent})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = resp.read(10000).decode("utf-8", errors="ignore")
                    title = ""
                    if "<title>" in body.lower():
                        try:
                            title = body.split("<title>")[1].split("</title>")[0].strip()
                        except IndexError:
                            pass
                    probe = ProbeResult(
                        endpoint=ep,
                        status_code=resp.status,
                        title=title,
                        content_type=resp.headers.get("Content-Type", ""),
                        server=resp.headers.get("Server", ""),
                        response_size=len(body),
                        body_sample=body[:1000],
                        is_live=True
                    )
                    results.append(probe)
            except urllib.error.HTTPError as e:
                probe = ProbeResult(
                    endpoint=ep,
                    status_code=e.code,
                    server=e.headers.get("Server", "") if e.headers else "",
                    content_type=e.headers.get("Content-Type", "") if e.headers else "",
                    is_live=True,
                    error=f"HTTP {e.code}"
                )
                results.append(probe)
            except Exception as e:
                results.append(ProbeResult(endpoint=ep, is_live=False, error=str(e)))
        return results
