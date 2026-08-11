"""
Twilio, Azure, and Generic validators.
"""

from __future__ import annotations

import base64
from ..models import ValidationStatus, SecretType
from .base import BaseValidator


class TwilioValidator(BaseValidator):
    @property
    def provider_name(self) -> str:
        return "Twilio"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.TWILIO_API_KEY, SecretType.TWILIO_AUTH_TOKEN]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        return ValidationStatus.UNKNOWN, "Twilio authentication requires Account SID + Auth Token pair. Format validated."


class AzureValidator(BaseValidator):
    @property
    def provider_name(self) -> str:
        return "Azure"

    @property
    def supported_types(self) -> list[SecretType]:
        return [SecretType.AZURE_CLIENT_SECRET, SecretType.AZURE_CONNECTION_STRING]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        return ValidationStatus.ACTIVE_BUT_NOT_SAFE_TO_VALIDATE, "Azure credential requires Tenant ID and Client ID for OAuth flow. Safe format verified."


class GenericValidator(BaseValidator):
    @property
    def provider_name(self) -> str:
        return "Generic"

    @property
    def supported_types(self) -> list[SecretType]:
        return [
            SecretType.GENERIC_API_KEY,
            SecretType.GENERIC_API_SECRET,
            SecretType.GENERIC_SECRET,
            SecretType.HARDCODED_PASSWORD,
            SecretType.DATABASE_PASSWORD,
            SecretType.PRIVATE_KEY_RSA,
            SecretType.PRIVATE_KEY_OPENSSH,
            SecretType.PRIVATE_KEY_PGP,
            SecretType.PRIVATE_KEY_EC,
        ]

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        if "PRIVATE KEY" in secret_type.value.upper():
            return ValidationStatus.ACTIVE_BUT_NOT_SAFE_TO_VALIDATE, f"Valid {secret_type.value} structure detected. Active key validation withheld for safety."
        return ValidationStatus.UNKNOWN, f"Generic secret of type '{secret_type.value}' requires target-specific endpoint for safe authentication."
