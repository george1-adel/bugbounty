"""
GitHub token management, rate-limit tracking, and configuration.

Tokens are loaded from environment variables or a gitignored file.
They are NEVER printed, logged, or included in any output.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import TokenStatus

RATE_LIMIT_BUFFER = 50
BACKOFF_BASE_SECONDS = 60
MAX_TOKEN_SCAN = 20
TOKEN_FILE_RELATIVE = "state/github_tokens.env"


class TokenManager:
    """Manages multiple GitHub tokens with automatic rotation and rate-limit tracking."""

    def __init__(self, project_root: Optional[str] = None):
        self._tokens: list[str] = []
        self._statuses: list[TokenStatus] = []
        self._current_index: int = 0
        self._project_root = project_root or self._find_project_root()
        self._load_tokens()

    def _find_project_root(self) -> str:
        current = Path(__file__).resolve().parent
        for _ in range(10):
            if (current / "CLAUDE.md").exists():
                return str(current)
            current = current.parent
        return str(Path(__file__).resolve().parent.parent.parent)

    def _load_tokens(self) -> None:
        seen: set[str] = set()
        # 1. Numbered env vars
        for i in range(1, MAX_TOKEN_SCAN + 1):
            val = os.environ.get(f"GITHUB_TOKEN_{i}", "").strip()
            if val and val not in seen:
                self._tokens.append(val)
                seen.add(val)
        # 2. Token file
        token_file = Path(self._project_root) / TOKEN_FILE_RELATIVE
        if token_file.exists():
            for line in token_file.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    _, _, val = line.partition("=")
                    val = val.strip().strip("'\"")
                else:
                    val = line
                if val and val not in seen:
                    self._tokens.append(val)
                    seen.add(val)
        # 3. Fallback
        fallback = os.environ.get("GITHUB_TOKEN", "").strip()
        if fallback and fallback not in seen:
            self._tokens.append(fallback)
        self._statuses = [TokenStatus(token_index=i) for i in range(len(self._tokens))]

    @property
    def token_count(self) -> int:
        return len(self._tokens)

    @property
    def has_tokens(self) -> bool:
        return len(self._tokens) > 0

    def get_current_token(self) -> Optional[str]:
        if not self._tokens:
            return None
        attempts = 0
        while attempts < len(self._tokens):
            status = self._statuses[self._current_index]
            if not status.is_exhausted:
                return self._tokens[self._current_index]
            self._current_index = (self._current_index + 1) % len(self._tokens)
            attempts += 1
        now = datetime.now(timezone.utc)
        for i, status in enumerate(self._statuses):
            if status.reset_time and now >= status.reset_time:
                status.is_exhausted = False
                status.remaining = status.limit
                self._current_index = i
                return self._tokens[i]
        return None

    def get_auth_header(self) -> Optional[dict[str, str]]:
        token = self.get_current_token()
        if token is None:
            return None
        return {"Authorization": f"token {token}"}

    def rotate(self) -> bool:
        if not self._tokens:
            return False
        self._statuses[self._current_index].is_exhausted = True
        for _ in range(len(self._tokens)):
            self._current_index = (self._current_index + 1) % len(self._tokens)
            if not self._statuses[self._current_index].is_exhausted:
                return True
        return False

    def update_rate_limit(self, remaining: int, limit: int, reset_epoch: int) -> None:
        status = self._statuses[self._current_index]
        status.remaining = remaining
        status.limit = limit
        status.reset_time = datetime.fromtimestamp(reset_epoch, tz=timezone.utc)
        status.requests_made += 1
        if remaining <= RATE_LIMIT_BUFFER:
            status.is_exhausted = True

    def should_rotate(self) -> bool:
        if not self._tokens:
            return False
        return self._statuses[self._current_index].remaining <= RATE_LIMIT_BUFFER

    def wait_for_reset(self) -> float:
        if self.get_current_token() is not None:
            return 0
        now = datetime.now(timezone.utc)
        soonest = float("inf")
        for status in self._statuses:
            if status.reset_time:
                delta = (status.reset_time - now).total_seconds()
                soonest = min(soonest, max(0, delta))
        return (soonest + 5) if soonest != float("inf") else BACKOFF_BASE_SECONDS

    def get_status_summary(self) -> dict:
        return {
            "total_tokens": len(self._tokens),
            "current_index": self._current_index,
            "statuses": [
                {"index": s.token_index, "remaining": s.remaining, "limit": s.limit,
                 "exhausted": s.is_exhausted, "requests_made": s.requests_made,
                 "reset_time": s.reset_time.isoformat() if s.reset_time else None}
                for s in self._statuses
            ],
        }

    def total_requests_made(self) -> int:
        return sum(s.requests_made for s in self._statuses)
