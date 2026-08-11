"""
Secret detection, sensitive keyword analysis, and redaction engine.
"""

from __future__ import annotations

import re
from .models import SensitivityClass, ExposureMatch, ProbeResult, SecurityFinding, FindingConfidence


class ExposureAnalyzer:
    """Detects credentials, sensitive paths, debug info, source maps, and API secrets."""

    # High-confidence credential patterns
    PATTERNS = [
        ("AWS Access Key ID", re.compile(r'\b(AKIA[0-9A-Z]{16})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("AWS Secret Key", re.compile(r'\b([a-zA-Z0-9+/]{40})\b'), SensitivityClass.POTENTIAL_SECRET),
        ("GitHub Personal Access Token", re.compile(r'\b(ghp_[a-zA-Z0-9]{36})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("GitHub Fine-Grained Token", re.compile(r'\b(github_pat_[a-zA-Z0-9]{22}_[a-zA-Z0-9]{59})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("Google API Key", re.compile(r'\b(AIzaSy[a-zA-Z0-9_\-]{33})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("Slack Token", re.compile(r'\b(xox[baprs]-[0-9a-zA-Z]{10,48})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("Stripe Live Secret Key", re.compile(r'\b(sk_live_[0-9a-zA-Z]{24,99})\b'), SensitivityClass.CONFIRMED_SECRET),
        ("Stripe Test Key", re.compile(r'\b(sk_test_[0-9a-zA-Z]{24,99})\b'), SensitivityClass.POTENTIAL_SECRET),
        ("JWT Token", re.compile(r'\b(eyJ[a-zA-Z0-9_\-]+\.eyJ[a-zA-Z0-9_\-]+\.[a-zA-Z0-9_\-]+)\b'), SensitivityClass.POTENTIAL_SECRET),
        ("RSA Private Key Header", re.compile(r'-----BEGIN RSA PRIVATE KEY-----'), SensitivityClass.CONFIRMED_SECRET),
        ("OpenSSH Private Key Header", re.compile(r'-----BEGIN OPENSSH PRIVATE KEY-----'), SensitivityClass.CONFIRMED_SECRET),
        ("Generic DB Connection String", re.compile(r'(postgres|mysql|mongodb\+srv|redis)://[a-zA-Z0-9_]+:[^@\s]+@[a-zA-Z0-9_\-\.]+:[0-9]+'), SensitivityClass.CONFIRMED_SECRET),
        ("Env File Variable Assignment", re.compile(r'^[A-Z0-9_]{3,30}\s*=\s*["\']?[a-zA-Z0-9_\-@#$%^&*]{8,}["\']?$', re.MULTILINE), SensitivityClass.SECURITY_CONFIGURATION),
    ]

    # Sensitive files and extension triggers
    SENSITIVE_FILES = [
        ".env", ".env.local", ".env.production", "config.json", "settings.py", "wp-config.php",
        "web.config", "application.properties", "database.yml", "id_rsa", ".git-credentials",
        ".npmrc", "docker-compose.yml", "swagger.json", "openapi.json", ".js.map"
    ]

    # False positive string list (must be excluded)
    PLACEHOLDERS = {
        "YOUR_API_KEY", "CHANGE_ME", "EXAMPLE_KEY", "AKIAIOSFODNN7EXAMPLE", "sk_test_12345",
        "00000000000000000000", "xxxxxxxxxxxxxxxx", "abcdef1234567890", "YOUR_SECRET_HERE"
    }

    def redact_secret(self, val: str) -> str:
        """Redact raw secret preserving prefix/suffix for context."""
        if not val or len(val) < 8:
            return "[REDACTED]"
        if val.startswith("AKIA"):
            return f"AKIA...{val[-4:]}"
        if val.startswith("ghp_"):
            return f"ghp_...{val[-4:]}"
        if val.startswith("AIza"):
            return f"AIza...{val[-4:]}"
        if val.startswith("sk_"):
            return f"sk_...{val[-4:]}"
        return f"{val[:3]}...{val[-4:]}"

    def analyze_content(self, text: str, location: str = "body") -> list[ExposureMatch]:
        """Scan text for sensitive patterns and secrets."""
        matches = []
        if not text:
            return matches

        for name, pattern, sens in self.PATTERNS:
            for m in pattern.finditer(text):
                raw_val = m.group(0)
                # Filter out obvious placeholders
                if any(p in raw_val for p in self.PLACEHOLDERS):
                    continue
                # Extract surrounding context snippet
                start = max(0, m.start() - 30)
                end = min(len(text), m.end() + 30)
                snippet = text[start:end].replace("\n", " ").strip()

                matches.append(ExposureMatch(
                    match_type="SECRET_PATTERN",
                    pattern_name=name,
                    redacted_value=self.redact_secret(raw_val),
                    sensitivity=sens,
                    context_snippet=snippet,
                    location=location
                ))

        return matches

    def analyze_probe(self, probe: ProbeResult) -> list[ExposureMatch]:
        """Analyze a probe result (URL, path, status, body)."""
        exposures = []
        path_lower = probe.endpoint.path.lower()

        # 1. Source Map exposure check
        if path_lower.endswith(".js.map"):
            exposures.append(ExposureMatch(
                match_type="EXPOSED_SOURCE_MAP",
                pattern_name="JavaScript Source Map File",
                redacted_value=probe.endpoint.path,
                sensitivity=SensitivityClass.SECURITY_CONFIGURATION,
                context_snippet="Publicly accessible JS Source Map reveals unminified source code.",
                location="url_path"
            ))

        # 2. Sensitive config/env files
        for sfile in self.SENSITIVE_FILES:
            if sfile in path_lower and probe.status_code == 200:
                exposures.append(ExposureMatch(
                    match_type="SENSITIVE_FILE_EXPOSURE",
                    pattern_name=f"Sensitive File ({sfile})",
                    redacted_value=probe.endpoint.path,
                    sensitivity=SensitivityClass.SECURITY_CONFIGURATION,
                    context_snippet=f"HTTP 200 OK on sensitive path '{probe.endpoint.path}'",
                    location="url_path"
                ))

        # 3. Stack trace / Exception detection
        if probe.status_code in (500, 502, 503) and probe.body_sample:
            b_lower = probe.body_sample.lower()
            if any(err in b_lower for err in ["exception", "stack trace", "traceback", "fatal error", "at com.", "at org."]):
                exposures.append(ExposureMatch(
                    match_type="STACK_TRACE_EXPOSURE",
                    pattern_name="Application Error Stack Trace",
                    redacted_value=f"HTTP {probe.status_code} Exception",
                    sensitivity=SensitivityClass.DEBUG_INFORMATION,
                    context_snippet=probe.body_sample[:150].replace("\n", " "),
                    location="response_body"
                ))

        # 4. Content secret scanning
        if probe.body_sample:
            content_exposures = self.analyze_content(probe.body_sample, location="response_body")
            exposures.extend(content_exposures)

        return exposures
