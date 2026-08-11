"""
URL and Endpoint Normalization Engine.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse, parse_qs
from .models import NormalizedEndpoint


class EndpointNormalizer:
    """Normalizes raw URLs, subdomains, IPs, and historical VT output lines."""

    URL_REGEX = re.compile(
        r'https?://[^\s<>\'"]+',
        re.IGNORECASE
    )

    IP_REGEX = re.compile(
        r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
    )

    def extract_urls_from_text(self, text: str) -> list[str]:
        """Extract all http/https URLs from raw text lines."""
        found = []
        for match in self.URL_REGEX.finditer(text):
            found.append(match.group(0).strip(".,;:)'\""))
        return found

    def normalize_line(self, line: str, source: str = "virustotal") -> list[NormalizedEndpoint]:
        """Convert a single line (URL, domain, IP, host:port) into NormalizedEndpoint objects."""
        line = line.strip()
        if not line or line.startswith("#"):
            return []

        results = []

        # If line contains explicit URLs
        urls = self.extract_urls_from_text(line)
        if urls:
            for url in urls:
                ep = self.parse_url(url, source=source)
                if ep:
                    results.append(ep)
            return results

        # If line looks like host:port or domain or IP
        if "://" not in line:
            # Check if domain/IP or host:port
            if ":" in line and not line.startswith("http"):
                parts = line.split(":", 1)
                host = parts[0].strip()
                try:
                    port = int(parts[1].split("/")[0].strip())
                except ValueError:
                    port = None
            else:
                host = line.split("/")[0].strip()
                port = None

            if host:
                # Add default http and https entries if host looks valid
                is_ip = bool(self.IP_REGEX.match(host))
                scheme = "https" if port == 443 else "http"
                ep = NormalizedEndpoint(
                    raw_input=line,
                    scheme=scheme,
                    host=host,
                    port=port,
                    path="/",
                    ip=host if is_ip else "",
                    domain="" if is_ip else host,
                    source=source
                )
                results.append(ep)

        return results

    def parse_url(self, raw_url: str, source: str = "virustotal") -> NormalizedEndpoint | None:
        """Parse a full URL string into NormalizedEndpoint."""
        try:
            parsed = urlparse(raw_url)
            scheme = parsed.scheme.lower() or "http"
            netloc = parsed.netloc

            if not netloc:
                return None

            if ":" in netloc:
                host_part, port_str = netloc.split(":", 1)
                try:
                    port = int(port_str)
                except ValueError:
                    port = None
            else:
                host_part = netloc
                port = 443 if scheme == "https" else 80

            host = host_part.lower().strip()
            path = parsed.path or "/"
            query = parsed.query or ""

            is_ip = bool(self.IP_REGEX.match(host))

            return NormalizedEndpoint(
                raw_input=raw_url,
                scheme=scheme,
                host=host,
                port=port,
                path=path,
                query=query,
                ip=host if is_ip else "",
                domain="" if is_ip else host,
                source=source
            )
        except Exception:
            return None

    def deduplicate(self, endpoints: list[NormalizedEndpoint]) -> list[NormalizedEndpoint]:
        """Deduplicate endpoints based on unique fingerprint."""
        seen = set()
        unique = []
        for ep in endpoints:
            if ep.fingerprint not in seen:
                seen.add(ep.fingerprint)
                unique.append(ep)
        return unique
