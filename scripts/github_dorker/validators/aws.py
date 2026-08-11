"""
AWS credential validator — uses STS GetCallerIdentity (read-only).
"""

from __future__ import annotations

import hashlib
import hmac
import datetime
import urllib.parse

from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class AWSValidator(BaseValidator):
    """Validate AWS credentials using STS GetCallerIdentity."""

    @property
    def provider_name(self) -> str:
        return "AWS"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.AWS_ACCESS_KEY, SecretType.AWS_SECRET_KEY]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        """
        Validate AWS credentials using STS GetCallerIdentity.
        This is a read-only, non-destructive endpoint that only returns
        the account ID and ARN of the caller.
        
        NOTE: AWS validation requires both access key ID and secret key.
        If we only have the access key ID, we can't validate fully.
        """
        if secret_type == SecretType.AWS_ACCESS_KEY:
            # We only have the access key ID — can confirm it looks valid but can't authenticate
            if secret_value.startswith("AKIA") and len(secret_value) == 20:
                return ValidationStatus.UNKNOWN, (
                    "AWS Access Key ID format is valid (AKIA prefix, 20 chars). "
                    "Cannot validate without the corresponding secret key."
                )
            return ValidationStatus.INVALID, "Does not match AWS Access Key ID format"

        # For secret keys, we would need the access key ID too
        return ValidationStatus.UNKNOWN, (
            "AWS Secret Key detected. Full validation requires pairing with "
            "the corresponding Access Key ID via STS GetCallerIdentity."
        )
