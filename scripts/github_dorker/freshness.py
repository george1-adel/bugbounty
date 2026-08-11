"""
Freshness checking — enforce the ≤3-year window for secret relevance.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional

from .models import FreshnessInfo


class FreshnessChecker:
    """Check whether a secret is recent enough to matter."""

    def __init__(self, max_age_years: int = 3):
        self.max_age_years = max_age_years
        self.now = datetime.now(timezone.utc)
        self.cutoff = self.now - timedelta(days=max_age_years * 365)

    def check(
        self,
        repo_created: Optional[str] = None,
        file_last_modified: Optional[str] = None,
        commit_date: Optional[str] = None,
        commits: Optional[list[dict]] = None,
    ) -> FreshnessInfo:
        """
        Evaluate freshness using available timestamps.
        A secret is fresh if any evidence places it within the window.
        """
        info = FreshnessInfo()

        # Parse dates
        if repo_created:
            info.repo_created = self._parse_date(repo_created)
        if file_last_modified:
            info.file_last_modified = self._parse_date(file_last_modified)
        if commit_date:
            info.last_commit_date = self._parse_date(commit_date)

        # Extract dates from commit history
        if commits:
            dates = []
            for c in commits:
                cd = c.get("commit", {}).get("committer", {}).get("date")
                if cd:
                    d = self._parse_date(cd)
                    if d:
                        dates.append(d)
            if dates:
                dates.sort()
                info.secret_introduced = dates[0]
                info.secret_last_modified = dates[-1]
                info.secret_last_seen = dates[-1]

        # Determine the most recent relevant date
        most_recent = self._most_recent(info)
        if most_recent:
            info.age_days = (self.now - most_recent).days
            info.is_within_window = most_recent >= self.cutoff
        else:
            # No date info — mark as uncertain but don't reject
            info.is_within_window = True
            info.age_days = None

        return info

    def _most_recent(self, info: FreshnessInfo) -> Optional[datetime]:
        """Get the most recent available timestamp."""
        candidates = [
            info.secret_last_seen,
            info.secret_last_modified,
            info.file_last_modified,
            info.last_commit_date,
        ]
        valid = [d for d in candidates if d is not None]
        return max(valid) if valid else None

    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse various date formats from GitHub API."""
        if not date_str:
            return None
        for fmt in [
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
        ]:
            try:
                dt = datetime.strptime(date_str, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
        return None
