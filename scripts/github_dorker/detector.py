"""
Secret pattern detection — regex-based detection with classification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .models import SecretType, Confidence


@dataclass
class SecretPattern:
    """A regex pattern for detecting a specific secret type."""
    name: str
    secret_type: SecretType
    pattern: re.Pattern
    confidence: Confidence = Confidence.MEDIUM_CONFIDENCE
    description: str = ""


# Compiled patterns — order matters for classification priority
PATTERNS: list[SecretPattern] = [
    # AWS
    SecretPattern("aws_access_key", SecretType.AWS_ACCESS_KEY,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>AKIA[0-9A-Z]{16})(?:["\'\s,;]|$)'),
                  Confidence.HIGH_CONFIDENCE, "AWS Access Key ID"),
    SecretPattern("aws_secret_key", SecretType.AWS_SECRET_KEY,
                  re.compile(r'(?:aws_secret_access_key|secret_access_key|aws_secret)\s*[=:]\s*["\']?(?P<secret>[A-Za-z0-9/+=]{40})["\']?',
                             re.IGNORECASE),
                  Confidence.HIGH_CONFIDENCE, "AWS Secret Access Key"),

    # GitHub
    SecretPattern("github_pat", SecretType.GITHUB_TOKEN,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>ghp_[A-Za-z0-9]{36,})'),
                  Confidence.HIGH_CONFIDENCE, "GitHub Personal Access Token"),
    SecretPattern("github_oauth", SecretType.GITHUB_TOKEN,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>gho_[A-Za-z0-9]{36,})'),
                  Confidence.HIGH_CONFIDENCE, "GitHub OAuth Token"),
    SecretPattern("github_app", SecretType.GITHUB_TOKEN,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>ghu_[A-Za-z0-9]{36,})'),
                  Confidence.HIGH_CONFIDENCE, "GitHub App User Token"),
    SecretPattern("github_fine", SecretType.GITHUB_TOKEN,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>github_pat_[A-Za-z0-9_]{82,})'),
                  Confidence.HIGH_CONFIDENCE, "GitHub Fine-Grained PAT"),

    # GitLab
    SecretPattern("gitlab_pat", SecretType.GITLAB_TOKEN,
                  re.compile(r'(?:^|["\'\s=:])(?P<secret>glpat-[A-Za-z0-9\-]{20,})'),
                  Confidence.HIGH_CONFIDENCE, "GitLab Personal Access Token"),

    # Slack
    SecretPattern("slack_bot", SecretType.SLACK_TOKEN,
                  re.compile(r'(?P<secret>xoxb-[0-9]{10,}-[0-9]{10,}-[A-Za-z0-9]{24,})'),
                  Confidence.HIGH_CONFIDENCE, "Slack Bot Token"),
    SecretPattern("slack_user", SecretType.SLACK_TOKEN,
                  re.compile(r'(?P<secret>xoxp-[0-9]{10,}-[0-9]{10,}-[0-9]{10,}-[a-f0-9]{32})'),
                  Confidence.HIGH_CONFIDENCE, "Slack User Token"),
    SecretPattern("slack_webhook", SecretType.SLACK_WEBHOOK,
                  re.compile(r'(?P<secret>https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+)'),
                  Confidence.HIGH_CONFIDENCE, "Slack Webhook URL"),

    # Stripe
    SecretPattern("stripe_secret", SecretType.STRIPE_SECRET_KEY,
                  re.compile(r'(?P<secret>sk_live_[A-Za-z0-9]{24,})'),
                  Confidence.CRITICAL_CONFIDENCE, "Stripe Live Secret Key"),
    SecretPattern("stripe_pub", SecretType.STRIPE_PUBLISHABLE_KEY,
                  re.compile(r'(?P<secret>pk_live_[A-Za-z0-9]{24,})'),
                  Confidence.LOW_CONFIDENCE, "Stripe Publishable Key (not secret)"),

    # Google / GCP
    SecretPattern("google_api_key", SecretType.GCP_API_KEY,
                  re.compile(r'(?P<secret>AIza[0-9A-Za-z_-]{35})'),
                  Confidence.MEDIUM_CONFIDENCE, "Google API Key"),
    SecretPattern("gcp_service_account", SecretType.GCP_SERVICE_ACCOUNT,
                  re.compile(r'"type"\s*:\s*"service_account"'),
                  Confidence.HIGH_CONFIDENCE, "GCP Service Account JSON"),

    # SendGrid
    SecretPattern("sendgrid_key", SecretType.SENDGRID_API_KEY,
                  re.compile(r'(?P<secret>SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43})'),
                  Confidence.HIGH_CONFIDENCE, "SendGrid API Key"),

    # Twilio
    SecretPattern("twilio_key", SecretType.TWILIO_API_KEY,
                  re.compile(r'(?P<secret>SK[0-9a-fA-F]{32})'),
                  Confidence.MEDIUM_CONFIDENCE, "Twilio API Key"),

    # Discord
    SecretPattern("discord_token", SecretType.DISCORD_TOKEN,
                  re.compile(r'(?P<secret>[MN][A-Za-z\d]{23,}\.[\w-]{6}\.[\w-]{27,})'),
                  Confidence.MEDIUM_CONFIDENCE, "Discord Bot Token"),

    # Private Keys
    SecretPattern("rsa_private_key", SecretType.PRIVATE_KEY_RSA,
                  re.compile(r'(?P<secret>-----BEGIN RSA PRIVATE KEY-----)'),
                  Confidence.CRITICAL_CONFIDENCE, "RSA Private Key"),
    SecretPattern("openssh_private_key", SecretType.PRIVATE_KEY_OPENSSH,
                  re.compile(r'(?P<secret>-----BEGIN OPENSSH PRIVATE KEY-----)'),
                  Confidence.CRITICAL_CONFIDENCE, "OpenSSH Private Key"),
    SecretPattern("pgp_private_key", SecretType.PRIVATE_KEY_PGP,
                  re.compile(r'(?P<secret>-----BEGIN PGP PRIVATE KEY BLOCK-----)'),
                  Confidence.CRITICAL_CONFIDENCE, "PGP Private Key Block"),
    SecretPattern("ec_private_key", SecretType.PRIVATE_KEY_EC,
                  re.compile(r'(?P<secret>-----BEGIN EC PRIVATE KEY-----)'),
                  Confidence.CRITICAL_CONFIDENCE, "EC Private Key"),

    # Heroku
    SecretPattern("heroku_api_key", SecretType.HEROKU_API_KEY,
                  re.compile(r'(?:HEROKU_API_KEY|heroku_api_key)\s*[=:]\s*["\']?(?P<secret>[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})["\']?',
                             re.IGNORECASE),
                  Confidence.HIGH_CONFIDENCE, "Heroku API Key"),

    # Square
    SecretPattern("square_access_token", SecretType.SQUARE_ACCESS_TOKEN,
                  re.compile(r'(?P<secret>sq0atp-[A-Za-z0-9_-]{22,})'),
                  Confidence.HIGH_CONFIDENCE, "Square Access Token"),

    # Shopify
    SecretPattern("shopify_token", SecretType.SHOPIFY_TOKEN,
                  re.compile(r'(?P<secret>shpat_[a-fA-F0-9]{32,})'),
                  Confidence.HIGH_CONFIDENCE, "Shopify Access Token"),

    # NPM
    SecretPattern("npm_token", SecretType.NPM_TOKEN,
                  re.compile(r'(?P<secret>npm_[A-Za-z0-9]{36,})'),
                  Confidence.HIGH_CONFIDENCE, "NPM Access Token"),

    # PyPI
    SecretPattern("pypi_token", SecretType.PYPI_TOKEN,
                  re.compile(r'(?P<secret>pypi-[A-Za-z0-9_-]{50,})'),
                  Confidence.HIGH_CONFIDENCE, "PyPI API Token"),

    # Database connection strings
    SecretPattern("mysql_connection", SecretType.DATABASE_CONNECTION_STRING,
                  re.compile(r'(?P<secret>mysql://[^\s"\']+:[^\s"\']+@[^\s"\']+)'),
                  Confidence.HIGH_CONFIDENCE, "MySQL Connection String"),
    SecretPattern("postgres_connection", SecretType.DATABASE_CONNECTION_STRING,
                  re.compile(r'(?P<secret>postgres(?:ql)?://[^\s"\']+:[^\s"\']+@[^\s"\']+)'),
                  Confidence.HIGH_CONFIDENCE, "PostgreSQL Connection String"),
    SecretPattern("mongodb_connection", SecretType.DATABASE_CONNECTION_STRING,
                  re.compile(r'(?P<secret>mongodb(?:\+srv)?://[^\s"\']+:[^\s"\']+@[^\s"\']+)'),
                  Confidence.HIGH_CONFIDENCE, "MongoDB Connection String"),

    # JWT
    SecretPattern("jwt_secret", SecretType.JWT_SECRET,
                  re.compile(r'(?:jwt_secret|JWT_SECRET|jwt_secret_key)\s*[=:]\s*["\']?(?P<secret>[^\s"\']{16,})["\']?',
                             re.IGNORECASE),
                  Confidence.MEDIUM_CONFIDENCE, "JWT Secret"),

    # Generic password patterns (lower confidence, need context)
    SecretPattern("password_env", SecretType.HARDCODED_PASSWORD,
                  re.compile(r'(?:PASSWORD|PASSWD|DB_PASS)\s*[=:]\s*["\']?(?P<secret>[^\s"\']{8,})["\']?'),
                  Confidence.LOW_CONFIDENCE, "Hardcoded password in env/config"),
]


class SecretDetector:
    """Detects secret patterns in text content."""

    def __init__(self):
        self.patterns = PATTERNS

    def detect(self, content: str) -> list[tuple[SecretPattern, str, int]]:
        """
        Detect secrets in content.
        Returns list of (pattern, matched_value, line_number) tuples.
        """
        findings: list[tuple[SecretPattern, str, int]] = []
        lines = content.split("\n")

        for line_num, line in enumerate(lines, 1):
            for pattern in self.patterns:
                match = pattern.pattern.search(line)
                if match:
                    try:
                        value = match.group("secret")
                    except IndexError:
                        value = match.group(0)
                    findings.append((pattern, value, line_num))

        return findings

    def detect_in_line(self, line: str) -> list[tuple[SecretPattern, str]]:
        """Detect secrets in a single line."""
        findings: list[tuple[SecretPattern, str]] = []
        for pattern in self.patterns:
            match = pattern.pattern.search(line)
            if match:
                try:
                    value = match.group("secret")
                except IndexError:
                    value = match.group(0)
                findings.append((pattern, value))
        return findings

    def classify_value(self, value: str) -> Optional[tuple[SecretType, Confidence]]:
        """Classify a single value against all patterns."""
        for pattern in self.patterns:
            if pattern.pattern.search(value):
                return (pattern.secret_type, pattern.confidence)
        return None
