"""
Slack validator — safe check using auth.test endpoint.
"""

from __future__ import annotations

import json
from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class SlackValidator(BaseValidator):
    """Validate Slack tokens via read-only auth.test endpoint."""

    @property
    def provider_name(self) -> str:
        return "Slack"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.SLACK_TOKEN, SecretType.SLACK_WEBHOOK]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        if secret_type == SecretType.SLACK_WEBHOOK:
            return ValidationStatus.ACTIVE_BUT_NOT_SAFE_TO_VALIDATE, "Slack Webhook URL validation skipped to avoid sending unwanted test messages to channels."

        headers = {
            "Authorization": f"Bearer {secret_value}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        status_code, resp_headers, body = self._safe_request(
            "https://slack.com/api/auth.test", headers=headers, method="POST"
        )

        if status_code == 200:
            try:
                data = json.loads(body)
                if data.get("ok"):
                    team = data.get("team", "unknown")
                    user = data.get("user", "unknown")
                    return ValidationStatus.ACTIVE, f"Slack token active for user '{user}' in workspace '{team}' (auth.test)."
                else:
                    err = data.get("error", "")
                    if err in ("invalid_auth", "token_revoked", "account_inactive"):
                        return ValidationStatus.REVOKED, f"Slack token inactive/revoked ({err})."
            except Exception:
                pass
        return ValidationStatus.UNKNOWN, f"Slack auth.test returned HTTP {status_code}."
