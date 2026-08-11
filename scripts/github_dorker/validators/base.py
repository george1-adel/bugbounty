"""
Base validator interface — all provider validators implement this.

Validation rules:
- Use ONLY read-only, non-destructive API endpoints
- Prefer identity/status/whoami endpoints
- NEVER create, delete, or modify resources
- NEVER access customer data
- If validation would require privileged access, return ACTIVE_BUT_NOT_SAFE_TO_VALIDATE
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Optional

from ..models import ValidationStatus, SecretType

logger = logging.getLogger("github_dorker")


class BaseValidator(ABC):
    """Abstract base class for credential validators."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name."""
        ...

    @property
    @abstractmethod
    def supported_types(self) -> list[SecretType]:
        """Secret types this validator can handle."""
        ...

    @abstractmethod
    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        """
        Validate a credential.
        
        Returns:
            (status, evidence_description)
        
        The evidence_description should explain what was checked
        without revealing the full credential.
        """
        ...

    def can_validate(self, secret_type: SecretType) -> bool:
        """Check if this validator supports the given secret type."""
        return secret_type in self.supported_types

    def _safe_request(
        self,
        url: str,
        headers: Optional[dict] = None,
        method: str = "GET",
        timeout: int = 10,
    ) -> tuple[int, dict, str]:
        """
        Make a safe HTTP request for validation.
        Returns (status_code, response_headers, response_body).
        """
        req = urllib.request.Request(url, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return resp.status, dict(resp.headers), body
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            return e.code, dict(e.headers) if e.headers else {}, body
        except Exception as e:
            logger.debug(f"Validation request failed: {e}")
            return 0, {}, str(e)


class ValidatorRegistry:
    """Registry of all available validators."""

    def __init__(self):
        self._validators: list[BaseValidator] = []

    def register(self, validator: BaseValidator) -> None:
        self._validators.append(validator)

    def find_validator(self, secret_type: SecretType) -> Optional[BaseValidator]:
        """Find the first validator that supports this secret type."""
        for v in self._validators:
            if v.can_validate(secret_type):
                return v
        return None

    def validate(self, secret_value: str, secret_type: SecretType) -> tuple[ValidationStatus, str]:
        """Validate a credential using the appropriate provider validator."""
        validator = self.find_validator(secret_type)
        if validator is None:
            return ValidationStatus.UNKNOWN, "No validator available for this secret type"
        try:
            return validator.validate(secret_value, secret_type)
        except Exception as e:
            logger.warning(f"Validation error: {e}")
            return ValidationStatus.UNKNOWN, f"Validation failed: {type(e).__name__}"
