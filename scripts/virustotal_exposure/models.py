"""
Data models for VirusTotal Endpoint & Exposure Analysis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any
import hashlib


class PriorityLevel(Enum):
    CRITICAL_REVIEW = "CRITICAL_REVIEW"
    HIGH_PRIORITY = "HIGH_PRIORITY"
    MEDIUM_PRIORITY = "MEDIUM_PRIORITY"
    LOW_PRIORITY = "LOW_PRIORITY"
    INFORMATIONAL = "INFORMATIONAL"


class SensitivityClass(Enum):
    PUBLIC = "PUBLIC"
    LOW_SENSITIVITY = "LOW_SENSITIVITY"
    INTERNAL_INFORMATION = "INTERNAL_INFORMATION"
    CREDENTIAL_INDICATOR = "CREDENTIAL_INDICATOR"
    POTENTIAL_SECRET = "POTENTIAL_SECRET"
    CONFIRMED_SECRET = "CONFIRMED_SECRET"
    PERSONAL_DATA = "PERSONAL_DATA"
    SECURITY_CONFIGURATION = "SECURITY_CONFIGURATION"
    DEBUG_INFORMATION = "DEBUG_INFORMATION"
    UNKNOWN = "UNKNOWN"


class FindingConfidence(Enum):
    CONFIRMED = "CONFIRMED"
    HIGH_CONFIDENCE = "HIGH CONFIDENCE"
    MEDIUM_CONFIDENCE = "MEDIUM CONFIDENCE"
    LOW_CONFIDENCE = "LOW CONFIDENCE"
    INFORMATIONAL = "INFORMATIONAL"


@dataclass
class NormalizedEndpoint:
    raw_input: str
    scheme: str = "http"
    host: str = ""
    port: Optional[int] = None
    path: str = "/"
    query: str = ""
    ip: str = ""
    domain: str = ""
    source: str = "virustotal"
    fingerprint: str = ""

    def __post_init__(self):
        if not self.fingerprint:
            # Build unique key for scheme + host + port + path + query
            port_str = f":{self.port}" if self.port and self.port not in (80, 443) else ""
            full_str = f"{self.scheme}://{self.host}{port_str}{self.path}"
            if self.query:
                full_str += f"?{self.query}"
            self.fingerprint = hashlib.sha256(full_str.lower().encode()).hexdigest()[:16]

    @property
    def url(self) -> str:
        port_str = f":{self.port}" if self.port and self.port not in (80, 443) else ""
        res = f"{self.scheme}://{self.host}{port_str}{self.path}"
        if self.query:
            res += f"?{self.query}"
        return res


@dataclass
class ProbeResult:
    endpoint: NormalizedEndpoint
    status_code: int = 0
    title: str = ""
    content_type: str = ""
    server: str = ""
    technologies: list[str] = field(default_factory=list)
    redirect_location: str = ""
    response_size: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body_sample: str = ""
    is_live: bool = False
    error: str = ""


@dataclass
class ExposureMatch:
    match_type: str
    pattern_name: str
    redacted_value: str
    sensitivity: SensitivityClass
    context_snippet: str = ""
    location: str = ""  # e.g., body, header, js, sourcemap


@dataclass
class EndpointScored:
    endpoint: NormalizedEndpoint
    probe: Optional[ProbeResult] = None
    score: int = 0
    priority: PriorityLevel = PriorityLevel.INFORMATIONAL
    reasons: list[str] = field(default_factory=list)
    exposures: list[ExposureMatch] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


@dataclass
class SecurityFinding:
    title: str
    asset: str
    url: str
    category: str
    evidence: str
    why_it_matters: str
    confidence: FindingConfidence
    potential_impact: str
    recommended_next_step: str
