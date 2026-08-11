"""
Stripe validator — safe read-only check on /v1/balance endpoint.
"""

from __future__ import annotations

import json
from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class StripeValidator(BaseValidator):
    """Validate Stripe secret keys using read-only GET /v1/balance endpoint."""

    @property
    def provider_name(self) -> str:
        return "Stripe"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.STRIPE_SECRET_KEY, SecretType.STRIPE_PUBLISHABLE_KEY]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        if secret_type == SecretType.STRIPE_PUBLISHABLE_KEY:
            return ValidationStatus.UNKNOWN, "Stripe publishable key is public by design; not a secret credential."

        headers = {
            "Authorization": f"Bearer {secret_value}",
            "User-Agent": "BugBounty-GithubDorker/1.0",
        }
        status_code, resp_headers, body = self._safe_request(
            "https://api.stripe.com/v1/balance", headers=headers
        )

        if status_code == 200:
            return ValidationStatus.ACTIVE, "Stripe secret key authenticated successfully via read-only GET /v1/balance endpoint."
        elif status_code == 401:
            return ValidationStatus.REVOKED, "Stripe key revoked or invalid (HTTP 401)."
        else:
            return ValidationStatus.UNKNOWN, f"HTTP {status_code} returned during Stripe validation."
