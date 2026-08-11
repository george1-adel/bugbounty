"""
Git history analysis — determine when secrets were introduced, modified, removed.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from .models import FreshnessInfo

logger = logging.getLogger("github_dorker")


class GitHistoryAnalyzer:
    """Analyze git history to understand a secret's lifecycle."""

    def analyze(
        self,
        commits: list[dict],
        secret_value: str = "",
        file_path: str = "",
    ) -> dict:
        """
        Analyze commit history for a file.

        Returns a dict with:
          - introduced: when the file/secret first appeared
          - last_modified: when the file was last changed
          - removed: if the file was deleted (based on commit messages)
          - authors: who committed changes
          - is_current: whether the secret likely still exists at HEAD
          - commit_count: total commits touching this file
        """
        result = {
            "introduced": None,
            "last_modified": None,
            "removed": None,
            "authors": [],
            "is_current": True,
            "commit_count": len(commits),
            "commits": [],
        }

        if not commits:
            return result

        authors = set()
        dates = []

        for commit in commits:
            commit_info = commit.get("commit", {})
            committer = commit_info.get("committer", {})
            author = commit_info.get("author", {})
            message = commit_info.get("message", "")
            date_str = committer.get("date", "")
            sha = commit.get("sha", "")

            dt = self._parse_date(date_str)
            if dt:
                dates.append(dt)

            author_name = author.get("name", "")
            if author_name:
                authors.add(author_name)

            result["commits"].append({
                "sha": sha[:12] if sha else "",
                "date": date_str,
                "author": author_name,
                "message": message[:200],
            })

            # Check for removal signals in commit messages
            msg_lower = message.lower()
            removal_signals = [
                "remove secret", "remove credential", "remove key",
                "delete secret", "delete credential", "revoke",
                "rotate key", "rotate secret", "cleanup",
                "remove password", "remove token",
            ]
            if any(sig in msg_lower for sig in removal_signals):
                result["removed"] = date_str
                result["is_current"] = False

        if dates:
            dates.sort()
            result["introduced"] = dates[-1].isoformat()  # oldest = last in reversed list
            result["last_modified"] = dates[0].isoformat()  # newest = first

            # GitHub returns commits newest-first, so:
            # dates[0] = most recent, dates[-1] = oldest
            result["introduced"] = dates[-1].isoformat()
            result["last_modified"] = dates[0].isoformat()

        result["authors"] = sorted(authors)
        return result

    def update_freshness(self, freshness: FreshnessInfo, history: dict) -> FreshnessInfo:
        """Update a FreshnessInfo with git history data."""
        if history.get("introduced"):
            dt = self._parse_date(history["introduced"])
            if dt:
                freshness.secret_introduced = dt

        if history.get("last_modified"):
            dt = self._parse_date(history["last_modified"])
            if dt:
                freshness.secret_last_modified = dt
                freshness.secret_last_seen = dt

        if history.get("removed"):
            dt = self._parse_date(history["removed"])
            if dt:
                freshness.secret_removed = dt

        return freshness

    def _parse_date(self, date_str: str) -> Optional[datetime]:
        if not date_str:
            return None
        for fmt in [
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S+00:00",
            "%Y-%m-%d",
        ]:
            try:
                dt = datetime.strptime(date_str, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
        return None
