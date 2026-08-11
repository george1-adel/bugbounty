"""
GitHub Token Validator — safe, read-only authentication check via /user endpoint.
"""

from __future__ import annotations

from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class GitHubTokenValidator(BaseValidator):
    """Validate GitHub PAT / OAuth tokens using the read-only /user endpoint."""

    @property
    def provider_name(self) -> str:
        return "GitHub"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.GITHUB_TOKEN, SecretType.GITHUB_OAUTH]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        headers = {
            "Authorization": f"token {secret_value}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "BugBounty-GithubDorker/1.0",
        }
        status_code, resp_headers, body = self._safe_request(
            "https://api.github.com/user", headers=headers
        )

        if status_code == 200:
            import json
            try:
                data = json.loads(body)
                login = data.get("login", "unknown")
                return (
                    ValidationStatus.ACTIVE,
                    f"Token authenticated successfully as GitHub user '{login}' via read-only /user endpoint."
                )
            except Exception:
                return ValidationStatus.ACTIVE, "Token authenticated successfully via /user endpoint."
        elif status_code == 401:
            return ValidationStatus.REVOKED, "HTTP 401 Unauthorized (token revoked or invalid)."
        elif status_code == 403:
            return ValidationStatus.ACTIVE_BUT_NOT_SAFE_TO_VALIDATE, "HTTP 403 Forbidden (token active but restricted or rate limited)."
        else:
            return ValidationStatus.UNKNOWN, f"Unexpected response status HTTP {status_code}."
