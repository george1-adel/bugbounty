"""
Data models for the GitHub Dorker secret discovery pipeline.

All models use dataclasses for clarity and type safety.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class TargetRelationship(Enum):
    DIRECTLY_RELATED = "DIRECTLY_RELATED"
    LIKELY_RELATED = "LIKELY_RELATED"
    UNCERTAIN = "UNCERTAIN"
    UNRELATED = "UNRELATED"
    THIRD_PARTY = "THIRD_PARTY"


class SecretClassification(Enum):
    REAL_SECRET = "REAL_SECRET"
    PLACEHOLDER = "PLACEHOLDER"
    EXAMPLE = "EXAMPLE"
    DOCUMENTATION_VALUE = "DOCUMENTATION_VALUE"
    TEST_CREDENTIAL = "TEST_CREDENTIAL"
    FAKE_CREDENTIAL = "FAKE_CREDENTIAL"
    REVOKED_CREDENTIAL = "REVOKED_CREDENTIAL"
    THIRD_PARTY_CREDENTIAL = "THIRD_PARTY_CREDENTIAL"
    UNKNOWN = "UNKNOWN"


class ValidationStatus(Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    REVOKED = "REVOKED"
    INVALID = "INVALID"
    UNKNOWN = "UNKNOWN"
    ACTIVE_BUT_NOT_SAFE_TO_VALIDATE = "ACTIVE_BUT_NOT_SAFE_TO_VALIDATE"


class Confidence(Enum):
    CRITICAL_CONFIDENCE = "CRITICAL"
    HIGH_CONFIDENCE = "HIGH"
    MEDIUM_CONFIDENCE = "MEDIUM"
    LOW_CONFIDENCE = "LOW"
    FALSE_POSITIVE = "FALSE_POSITIVE"


class FindingVerdict(Enum):
    REPORTABLE = "REPORTABLE"
    PROBABLY_REPORTABLE = "PROBABLY_REPORTABLE"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"
    FALSE_POSITIVE = "FALSE_POSITIVE"


class SecretType(Enum):
    AWS_ACCESS_KEY = "AWS Access Key"
    AWS_SECRET_KEY = "AWS Secret Key"
    GCP_API_KEY = "GCP API Key"
    GCP_SERVICE_ACCOUNT = "GCP Service Account Key"
    AZURE_CLIENT_SECRET = "Azure Client Secret"
    AZURE_CONNECTION_STRING = "Azure Connection String"
    GITHUB_TOKEN = "GitHub Token"
    GITHUB_OAUTH = "GitHub OAuth Secret"
    GITLAB_TOKEN = "GitLab Token"
    SLACK_TOKEN = "Slack Token"
    SLACK_WEBHOOK = "Slack Webhook"
    DISCORD_TOKEN = "Discord Token"
    STRIPE_SECRET_KEY = "Stripe Secret Key"
    STRIPE_PUBLISHABLE_KEY = "Stripe Publishable Key"
    TWILIO_API_KEY = "Twilio API Key"
    TWILIO_AUTH_TOKEN = "Twilio Auth Token"
    SENDGRID_API_KEY = "SendGrid API Key"
    FIREBASE_KEY = "Firebase Key"
    JWT_SECRET = "JWT Secret"
    OAUTH_CLIENT_SECRET = "OAuth Client Secret"
    GENERIC_API_KEY = "API Key"
    GENERIC_API_SECRET = "API Secret"
    PRIVATE_KEY_RSA = "RSA Private Key"
    PRIVATE_KEY_OPENSSH = "OpenSSH Private Key"
    PRIVATE_KEY_PGP = "PGP Private Key"
    PRIVATE_KEY_EC = "EC Private Key"
    DATABASE_PASSWORD = "Database Password"
    DATABASE_CONNECTION_STRING = "Database Connection String"
    SMTP_PASSWORD = "SMTP Password"
    WEBHOOK_SECRET = "Webhook Secret"
    HEROKU_API_KEY = "Heroku API Key"
    MAILGUN_API_KEY = "Mailgun API Key"
    MAILCHIMP_API_KEY = "Mailchimp API Key"
    SQUARE_ACCESS_TOKEN = "Square Access Token"
    PAYPAL_SECRET = "PayPal Secret"
    SHOPIFY_TOKEN = "Shopify Token"
    DATADOG_API_KEY = "Datadog API Key"
    CLOUDFLARE_API_KEY = "Cloudflare API Key"
    DIGITALOCEAN_TOKEN = "DigitalOcean Token"
    NPM_TOKEN = "NPM Token"
    PYPI_TOKEN = "PyPI Token"
    DOCKER_AUTH = "Docker Auth"
    SSH_PASSWORD = "SSH Password"
    LDAP_PASSWORD = "LDAP Password"
    HARDCODED_PASSWORD = "Hardcoded Password"
    GENERIC_SECRET = "Generic Secret"
    UNKNOWN = "Unknown"


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class TokenStatus:
    """Tracks the status of a GitHub API token."""
    token_index: int
    remaining: int = 5000
    limit: int = 5000
    reset_time: Optional[datetime] = None
    is_exhausted: bool = False
    requests_made: int = 0


@dataclass
class SearchResult:
    """A raw result from a GitHub search query."""
    repository: str
    file_path: str
    file_url: str
    html_url: str
    commit_sha: Optional[str] = None
    matched_line: Optional[str] = None
    matched_line_number: Optional[int] = None
    score: float = 0.0
    query: str = ""


@dataclass
class SecretCandidate:
    """A candidate secret extracted from a search result."""
    raw_value: str
    secret_type: SecretType = SecretType.UNKNOWN
    pattern_name: str = ""
    repository: str = ""
    file_path: str = ""
    file_url: str = ""
    html_url: str = ""
    line_number: Optional[int] = None
    commit_sha: Optional[str] = None
    surrounding_context: str = ""
    query_source: str = ""

    @property
    def fingerprint(self) -> str:
        """SHA-256 hash of the raw value for deduplication without storing the secret."""
        return hashlib.sha256(self.raw_value.encode()).hexdigest()

    @property
    def redacted_value(self) -> str:
        """Redacted version of the secret for safe display."""
        v = self.raw_value
        if len(v) <= 8:
            return "[REDACTED]"
        show_start = min(4, len(v) // 4)
        show_end = min(4, len(v) // 4)
        return f"{v[:show_start]}...{v[-show_end:]}"


@dataclass
class FreshnessInfo:
    """Timestamps related to a secret's lifecycle."""
    secret_introduced: Optional[datetime] = None
    secret_last_modified: Optional[datetime] = None
    secret_last_seen: Optional[datetime] = None
    secret_removed: Optional[datetime] = None
    repo_created: Optional[datetime] = None
    file_last_modified: Optional[datetime] = None
    last_commit_date: Optional[datetime] = None
    is_within_window: bool = True
    age_days: Optional[int] = None


@dataclass
class OwnershipInfo:
    """Ownership verification results."""
    relationship: TargetRelationship = TargetRelationship.UNCERTAIN
    evidence: list[str] = field(default_factory=list)
    repo_owner: str = ""
    repo_org: str = ""
    is_company_org: bool = False
    domain_match: bool = False
    email_match: bool = False
    readme_mentions_target: bool = False
    description_mentions_target: bool = False


@dataclass
class Finding:
    """A fully processed, validated finding ready for reporting."""
    title: str = ""
    secret_type: SecretType = SecretType.UNKNOWN
    repository: str = ""
    file_path: str = ""
    line_number: Optional[int] = None
    commit_sha: Optional[str] = None
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    relationship: TargetRelationship = TargetRelationship.UNCERTAIN
    provider: str = ""
    validation_status: ValidationStatus = ValidationStatus.UNKNOWN
    confidence: Confidence = Confidence.LOW_CONFIDENCE
    classification: SecretClassification = SecretClassification.UNKNOWN
    verdict: FindingVerdict = FindingVerdict.NEEDS_MANUAL_REVIEW
    impact: str = ""
    evidence: str = ""
    redacted_secret: str = "[REDACTED]"
    fingerprint: str = ""
    recommended_severity: str = ""
    freshness: Optional[FreshnessInfo] = None
    ownership: Optional[OwnershipInfo] = None

    # Internal — never included in reports
    _raw_value: str = field(default="", repr=False)


@dataclass
class TargetConfig:
    """Target configuration for a dorking session."""
    domain: str = ""
    company: str = ""
    github_org: str = ""
    github_users: list[str] = field(default_factory=list)
    known_repos: list[str] = field(default_factory=list)
    subdomains: list[str] = field(default_factory=list)
    product_names: list[str] = field(default_factory=list)
    brand_names: list[str] = field(default_factory=list)
    package_names: list[str] = field(default_factory=list)
    email_domains: list[str] = field(default_factory=list)
    max_age_years: int = 3

    def all_identifiers(self) -> list[str]:
        """Return all unique identifiers for search queries."""
        ids = set()
        if self.domain:
            ids.add(self.domain)
            # Also add base domain without TLD for broader matching
            parts = self.domain.split(".")
            if len(parts) >= 2:
                ids.add(parts[0])
        if self.company:
            ids.add(self.company)
            # Normalized versions
            ids.add(self.company.lower().replace(" ", "-"))
            ids.add(self.company.lower().replace(" ", "_"))
            ids.add(self.company.lower().replace(" ", ""))
        if self.github_org:
            ids.add(self.github_org)
        for u in self.github_users:
            ids.add(u)
        for r in self.known_repos:
            ids.add(r)
        for s in self.subdomains:
            ids.add(s)
        for p in self.product_names:
            ids.add(p)
        for b in self.brand_names:
            ids.add(b)
        for pkg in self.package_names:
            ids.add(pkg)
        return sorted(ids - {""})


@dataclass
class PipelineStats:
    """Statistics from a pipeline run."""
    queries_executed: int = 0
    raw_results: int = 0
    candidates_extracted: int = 0
    after_context_filter: int = 0
    after_ownership_filter: int = 0
    after_freshness_filter: int = 0
    after_dedup: int = 0
    validated: int = 0
    reportable: int = 0
    manual_review: int = 0
    false_positives: int = 0
    tokens_used: int = 0
    api_calls_made: int = 0
