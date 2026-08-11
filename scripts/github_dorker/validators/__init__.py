"""Validator package with automated registry initialization."""

from .base import BaseValidator, ValidatorRegistry
from .aws import AWSValidator
from .github_token import GitHubTokenValidator
from .google import GoogleValidator
from .stripe import StripeValidator
from .slack import SlackValidator
from .generic import TwilioValidator, AzureValidator, GenericValidator


def get_default_registry() -> ValidatorRegistry:
    """Create and return a ValidatorRegistry pre-populated with all provider validators."""
    registry = ValidatorRegistry()
    registry.register(AWSValidator())
    registry.register(GitHubTokenValidator())
    registry.register(GoogleValidator())
    registry.register(StripeValidator())
    registry.register(SlackValidator())
    registry.register(TwilioValidator())
    registry.register(AzureValidator())
    registry.register(GenericValidator())
    return registry
