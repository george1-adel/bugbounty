"""
Prioritization engine and score calculator for VT endpoints.
"""

from __future__ import annotations

import re
from .models import (
    NormalizedEndpoint,
    ProbeResult,
    EndpointScored,
    PriorityLevel,
    ExposureMatch,
    SensitivityClass,
    SecurityFinding,
    FindingConfidence,
)


class Prioritizer:
    """Scores endpoints based on path keywords, liveness, status code, and exposed secrets."""

    HIGH_PRIORITY_SUBDOMAINS = {
        "admin", "api", "auth", "login", "sso", "oauth", "internal", "staging",
        "stage", "dev", "development", "preprod", "management", "console",
        "portal", "dashboard", "vpn", "gateway", "graphql"
    }

    MEDIUM_PRIORITY_SUBDOMAINS = {
        "app", "backend", "service", "services", "cdn", "static", "support", "test", "qa"
    }

    LOW_PRIORITY_SUBDOMAINS = {
        "www", "blog", "docs", "status", "marketing", "assets", "images"
    }

    CRITICAL_PATH_KEYWORDS = [
        "/admin", "/administrator", "/login", "/signin", "/auth", "/oauth",
        "/api", "/graphql", "/swagger", "/swagger-ui", "/openapi", "/api-docs",
        "/actuator", "/debug", "/console", "/internal", "/private", "/staging",
        "/dev", "/test", "/management", "/metrics", "/health"
    ]

    def score_endpoint(self, ep: NormalizedEndpoint, probe: ProbeResult | None, exposures: list[ExposureMatch]) -> EndpointScored:
        score = 0
        reasons = []
        tags = []

        # 1. Host priority check
        sub_part = ep.host.split(".")[0].lower()
        if sub_part in self.HIGH_PRIORITY_SUBDOMAINS:
            score += 5
            reasons.append(f"High-priority host keyword '{sub_part}'")
            tags.append("high_host")
        elif sub_part in self.MEDIUM_PRIORITY_SUBDOMAINS:
            score += 2
            reasons.append(f"Medium-priority host keyword '{sub_part}'")
            tags.append("med_host")
        elif sub_part in self.LOW_PRIORITY_SUBDOMAINS:
            score += 0

        # 2. Critical path keywords check
        path_lower = ep.path.lower()
        for kw in self.CRITICAL_PATH_KEYWORDS:
            if kw in path_lower:
                score += 6
                reasons.append(f"Critical path keyword '{kw}'")
                tags.append("critical_path")
                break

        # 3. Liveness and Status Code
        if probe and probe.is_live:
            if probe.status_code == 200:
                score += 3
                reasons.append("HTTP 200 OK live response")
            elif probe.status_code in (401, 403):
                score += 4
                reasons.append(f"Authentication / Access Controlled (HTTP {probe.status_code})")
                tags.append("auth_boundary")
            elif probe.status_code in (500, 502, 503):
                score += 3
                reasons.append(f"Server Error Status (HTTP {probe.status_code})")
                tags.append("server_error")

            # API / Documentation / Swagger detection
            if any(term in probe.title.lower() for term in ["swagger", "openapi", "api documentation", "graphql", "actuator"]):
                score += 7
                reasons.append("API Documentation / Console detected in title")
                tags.append("api_docs")

            if probe.technologies:
                score += 1
                reasons.append(f"Technologies detected: {', '.join(probe.technologies[:3])}")

        # 4. Exposure scoring
        for exp in exposures:
            if exp.sensitivity == SensitivityClass.CONFIRMED_SECRET:
                score += 10
                reasons.append(f"Confirmed secret match: {exp.pattern_name}")
                tags.append("secret_found")
            elif exp.sensitivity == SensitivityClass.SECURITY_CONFIGURATION:
                score += 8
                reasons.append(f"Exposed security config: {exp.pattern_name}")
                tags.append("config_exposed")
            elif exp.sensitivity == SensitivityClass.DEBUG_INFORMATION:
                score += 5
                reasons.append(f"Exposed debug info: {exp.pattern_name}")
                tags.append("debug_exposed")

        # Assign priority level
        if score >= 15:
            priority = PriorityLevel.CRITICAL_REVIEW
        elif score >= 10:
            priority = PriorityLevel.HIGH_PRIORITY
        elif score >= 6:
            priority = PriorityLevel.MEDIUM_PRIORITY
        elif score >= 3:
            priority = PriorityLevel.LOW_PRIORITY
        else:
            priority = PriorityLevel.INFORMATIONAL

        return EndpointScored(
            endpoint=ep,
            probe=probe,
            score=score,
            priority=priority,
            reasons=reasons,
            exposures=exposures,
            tags=tags
        )

    def generate_findings(self, scored_endpoints: list[EndpointScored]) -> list[SecurityFinding]:
        """Convert high-score exposures into formal SecurityFindings."""
        findings = []

        for item in scored_endpoints:
            ep = item.endpoint
            probe = item.probe
            for exp in item.exposures:
                if exp.sensitivity in (SensitivityClass.CONFIRMED_SECRET, SensitivityClass.SECURITY_CONFIGURATION):
                    finding = SecurityFinding(
                        title=f"Potential Sensitive Data Exposure ({exp.pattern_name}) at {ep.host}",
                        asset=ep.host,
                        url=ep.url,
                        category="Information Disclosure / Hardcoded Secrets",
                        evidence=f"Match: {exp.pattern_name} | Snippet: {exp.context_snippet}",
                        why_it_matters="Exposed credentials or security configurations in publicly accessible endpoints allow unauthorized access.",
                        confidence=FindingConfidence.HIGH_CONFIDENCE if exp.sensitivity == SensitivityClass.CONFIRMED_SECRET else FindingConfidence.MEDIUM_CONFIDENCE,
                        potential_impact="Unauthorized access to target infrastructure, APIs, or internal data.",
                        recommended_next_step="Manually verify token validity in a non-destructive manner and revoke/rotate immediately."
                    )
                    findings.append(finding)

                elif "api_docs" in item.tags and probe and probe.status_code == 200:
                    finding = SecurityFinding(
                        title=f"Exposed Public API Documentation / Console at {ep.host}",
                        asset=ep.host,
                        url=ep.url,
                        category="Information Disclosure / API Exposure",
                        evidence=f"HTTP 200 OK | Title: '{probe.title}' | Path: {ep.path}",
                        why_it_matters="Publicly accessible API documentation reveals internal endpoints, parameters, and authentication schemas.",
                        confidence=FindingConfidence.CONFIRMED,
                        potential_impact="Increased attack surface visibility for API parameter tampering and authorization testing.",
                        recommended_next_step="Review API documentation endpoints for unauthenticated or internal-only methods."
                    )
                    findings.append(finding)

        return findings
