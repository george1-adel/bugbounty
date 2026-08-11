"""
Google / GCP API key validator — safe check via Google API key endpoint.
"""

from __future__ import annotations

from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class GoogleValidator(BaseValidator):
    """Validate Google API keys using non-destructive API checks."""

    @property
    def provider_name(self) -> str:
        return "Google"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.GCP_API_KEY]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        # Non-destructive call to custom search API or maps identity (without consuming quota heavily)
        url = f"https://www.googleapis.com/customsearch/v1?key={secret_value}&q=test"
        status_code, resp_headers, body = self._safe_request(url)

        if status_code == 200:
            return ValidationStatus.ACTIVE, "API key authenticated successfully on Google Custom Search API."
        elif status_code == 400 and "API key not valid" in body:
            return ValidationStatus.INVALID, "Google API key is invalid."
        elif status_code == 403:
            if "keyExpired" in body or "API key expired" in body:
                return ValidationStatus.REVOKED, "Google API key expired or revoked."
            return ValidationStatus.ACTIVE, "Key is active but API service/IP restricted (HTTP 403)."
        else:
            return ValidationStatus.UNKNOWN, f"Response HTTP {status_code}."
