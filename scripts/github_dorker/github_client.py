"""
GitHub API client with token rotation, rate-limit handling, and retry logic.
"""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

from .config import TokenManager
from .models import SearchResult

logger = logging.getLogger("github_dorker")

API_BASE = "https://api.github.com"
SEARCH_CODE_URL = f"{API_BASE}/search/code"
SEARCH_REPOS_URL = f"{API_BASE}/search/repositories"
MAX_RETRIES = 3
PER_PAGE = 100  # max allowed by GitHub
MAX_PAGES_PER_QUERY = 10  # GitHub limits to 1000 results (10 pages × 100)


class GitHubClient:
    """GitHub API client with automatic token rotation and rate-limit handling."""

    def __init__(self, token_manager: TokenManager):
        self.tm = token_manager
        self._request_count = 0
        self._cache: dict[str, Any] = {}

    def _make_request(self, url: str, headers: Optional[dict] = None) -> tuple[dict, dict]:
        """Make an authenticated API request with retry/rotation logic."""
        if url in self._cache:
            return self._cache[url], {}

        for attempt in range(MAX_RETRIES):
            auth = self.tm.get_auth_header()
            if auth is None:
                wait = self.tm.wait_for_reset()
                if wait > 0:
                    logger.info(f"All tokens exhausted, waiting {wait:.0f}s")
                    time.sleep(min(wait, 300))
                    auth = self.tm.get_auth_header()
                if auth is None:
                    raise RuntimeError("No GitHub tokens available")

            req_headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "BugBounty-GithubDorker/1.0",
                **auth,
                **(headers or {}),
            }

            req = urllib.request.Request(url, headers=req_headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    self._request_count += 1
                    resp_headers = dict(resp.headers)
                    # Update rate limits
                    remaining = int(resp_headers.get("X-RateLimit-Remaining", 5000))
                    limit = int(resp_headers.get("X-RateLimit-Limit", 5000))
                    reset_epoch = int(resp_headers.get("X-RateLimit-Reset", 0))
                    if reset_epoch:
                        self.tm.update_rate_limit(remaining, limit, reset_epoch)

                    data = json.loads(resp.read().decode())
                    self._cache[url] = data
                    return data, resp_headers

            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code == 403:
                    # Rate limited — rotate token
                    logger.warning(f"Rate limited (HTTP {e.code}), rotating token")
                    retry_after = int(e.headers.get("Retry-After", 60))
                    if not self.tm.rotate():
                        logger.info(f"All tokens exhausted, waiting {retry_after}s")
                        time.sleep(min(retry_after, 300))
                    continue
                elif e.code == 422:
                    logger.warning(f"Validation error for {url}: {e.read().decode()}")
                    return {"items": [], "total_count": 0}, {}
                elif e.code == 404:
                    # Genuine not-found (e.g. file no longer exists at this ref) — retrying
                    # burns quota for nothing.
                    return {}, {}
                else:
                    logger.error(f"HTTP {e.code} for {url}")
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(2 ** attempt)
                        continue
                    raise
            except (urllib.error.URLError, TimeoutError) as e:
                logger.warning(f"Request error: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise

        return {"items": [], "total_count": 0}, {}

    def search_code(self, query: str, max_pages: int = MAX_PAGES_PER_QUERY) -> list[SearchResult]:
        """Search GitHub code with pagination."""
        results: list[SearchResult] = []
        for page in range(1, max_pages + 1):
            encoded_q = urllib.parse.quote(query, safe="")
            url = f"{SEARCH_CODE_URL}?q={encoded_q}&per_page={PER_PAGE}&page={page}"

            data, _ = self._make_request(url)
            items = data.get("items", [])
            if not items:
                break

            for item in items:
                repo = item.get("repository", {})
                results.append(SearchResult(
                    repository=repo.get("full_name", ""),
                    file_path=item.get("path", ""),
                    file_url=item.get("url", ""),
                    html_url=item.get("html_url", ""),
                    commit_sha=item.get("sha", ""),
                    score=item.get("score", 0),
                    query=query,
                ))

            total = data.get("total_count", 0)
            if page * PER_PAGE >= total:
                break
            # Brief pause between pages to be respectful
            time.sleep(0.5)

        return results

    def search_repos(self, query: str, max_pages: int = 3) -> list[dict]:
        """Search GitHub repositories."""
        results: list[dict] = []
        for page in range(1, max_pages + 1):
            encoded_q = urllib.parse.quote(query, safe="")
            url = f"{SEARCH_REPOS_URL}?q={encoded_q}&per_page={PER_PAGE}&page={page}"

            data, _ = self._make_request(url)
            items = data.get("items", [])
            if not items:
                break
            results.extend(items)

            total = data.get("total_count", 0)
            if page * PER_PAGE >= total:
                break
            time.sleep(0.5)

        return results

    def get_repo_info(self, full_name: str) -> Optional[dict]:
        """Get repository metadata."""
        url = f"{API_BASE}/repos/{full_name}"
        try:
            data, _ = self._make_request(url)
            return data
        except Exception as e:
            logger.warning(f"Failed to get repo info for {full_name}: {e}")
            return None

    def get_file_content(self, full_name: str, path: str, ref: Optional[str] = None) -> Optional[str]:
        """Get file content from a repository."""
        url = f"{API_BASE}/repos/{full_name}/contents/{path}"
        if ref:
            url += f"?ref={ref}"
        try:
            data, _ = self._make_request(url)
            if isinstance(data, dict) and data.get("encoding") == "base64":
                import base64
                return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
            return data.get("content", "")
        except Exception:
            return None

    def get_commits_for_file(self, full_name: str, path: str, max_commits: int = 10) -> list[dict]:
        """Get commit history for a specific file."""
        encoded_path = urllib.parse.quote(path, safe="")
        url = f"{API_BASE}/repos/{full_name}/commits?path={encoded_path}&per_page={max_commits}"
        try:
            data, _ = self._make_request(url)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def get_org_info(self, org: str) -> Optional[dict]:
        """Get organization metadata."""
        url = f"{API_BASE}/orgs/{org}"
        try:
            data, _ = self._make_request(url)
            return data
        except Exception:
            return None

    def get_org_repos(self, org: str, max_pages: int = 5) -> list[dict]:
        """List repositories for an organization."""
        repos: list[dict] = []
        for page in range(1, max_pages + 1):
            url = f"{API_BASE}/orgs/{org}/repos?per_page={PER_PAGE}&page={page}&sort=updated"
            try:
                data, _ = self._make_request(url)
                if not isinstance(data, list) or not data:
                    break
                repos.extend(data)
            except Exception:
                break
            time.sleep(0.3)
        return repos

    def get_user_info(self, username: str) -> Optional[dict]:
        """Get user profile metadata."""
        url = f"{API_BASE}/users/{username}"
        try:
            data, _ = self._make_request(url)
            return data
        except Exception:
            return None

    @property
    def request_count(self) -> int:
        return self._request_count
