"""
Context analysis — determine if a detected secret is real, fake, placeholder, test, etc.
"""

from __future__ import annotations

import re
from .models import SecretClassification


# Patterns that indicate a placeholder/example/test value
PLACEHOLDER_PATTERNS = [
    re.compile(r"YOUR[_\s]?API[_\s]?KEY", re.IGNORECASE),
    re.compile(r"CHANGE[_\s]?ME", re.IGNORECASE),
    re.compile(r"EXAMPLE[_\s]?KEY", re.IGNORECASE),
    re.compile(r"TEST[_\s]?KEY", re.IGNORECASE),
    re.compile(r"DUMMY[_\s]?TOKEN", re.IGNORECASE),
    re.compile(r"FAKE[_\s]?", re.IGNORECASE),
    re.compile(r"REPLACE[_\s]?ME", re.IGNORECASE),
    re.compile(r"INSERT[_\s]?YOUR", re.IGNORECASE),
    re.compile(r"<[A-Z_]+>"),  # <API_KEY>, <SECRET>, etc.
    re.compile(r"\{[A-Z_]+\}"),  # {API_KEY}, {SECRET}, etc.
    re.compile(r"xxx+", re.IGNORECASE),
    re.compile(r"000+"),
    re.compile(r"sample", re.IGNORECASE),
    re.compile(r"placeholder", re.IGNORECASE),
    re.compile(r"todo", re.IGNORECASE),
    re.compile(r"fixme", re.IGNORECASE),
    re.compile(r"your[_\-]?secret", re.IGNORECASE),
    re.compile(r"put[_\-]?your", re.IGNORECASE),
    re.compile(r"enter[_\-]?your", re.IGNORECASE),
    re.compile(r"fill[_\-]?in", re.IGNORECASE),
]

# Known example/documentation credential values
KNOWN_EXAMPLES = {
    "AKIAIOSFODNN7EXAMPLE",
    "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    "AKIAI44QH8DHBEXAMPLE",
    "je7MtGbClwBF/2Zp9Utk/h3yCo8nvbEXAMPLEKEY",
    "sk_test_",  # Stripe test keys start this way
    "pk_test_",
    "password",
    "admin",
    "root",
    "test",
    "1234567890",
    "abcdef",
    "secret",
    "changeme",
}

# File paths that typically contain example/documentation
DOC_PATH_PATTERNS = [
    re.compile(r"example", re.IGNORECASE),
    re.compile(r"sample", re.IGNORECASE),
    re.compile(r"demo", re.IGNORECASE),
    re.compile(r"tutorial", re.IGNORECASE),
    re.compile(r"doc[s]?/", re.IGNORECASE),
    re.compile(r"README", re.IGNORECASE),
    re.compile(r"CONTRIBUTING", re.IGNORECASE),
    re.compile(r"test[s]?/", re.IGNORECASE),
    re.compile(r"spec[s]?/", re.IGNORECASE),
    re.compile(r"fixture[s]?/", re.IGNORECASE),
    re.compile(r"mock[s]?/", re.IGNORECASE),
    re.compile(r"__test__", re.IGNORECASE),
    re.compile(r"\.example$", re.IGNORECASE),
    re.compile(r"\.sample$", re.IGNORECASE),
    re.compile(r"\.template$", re.IGNORECASE),
]

# Variable names that suggest test/example usage
TEST_VAR_PATTERNS = [
    re.compile(r"test_", re.IGNORECASE),
    re.compile(r"_test$", re.IGNORECASE),
    re.compile(r"mock_", re.IGNORECASE),
    re.compile(r"fake_", re.IGNORECASE),
    re.compile(r"dummy_", re.IGNORECASE),
    re.compile(r"sample_", re.IGNORECASE),
    re.compile(r"example_", re.IGNORECASE),
    re.compile(r"demo_", re.IGNORECASE),
]


class ContextAnalyzer:
    """Analyzes surrounding context to classify a secret candidate."""

    def classify(
        self,
        raw_value: str,
        file_path: str = "",
        surrounding_context: str = "",
        variable_name: str = "",
        repo_description: str = "",
        commit_message: str = "",
    ) -> SecretClassification:
        """
        Classify whether a candidate secret is real, placeholder, example, etc.
        """
        # Check against known example values
        if raw_value in KNOWN_EXAMPLES:
            return SecretClassification.EXAMPLE

        for prefix in ("sk_test_", "pk_test_", "rk_test_"):
            if raw_value.startswith(prefix):
                return SecretClassification.TEST_CREDENTIAL

        # Check the raw value for placeholder patterns
        for pattern in PLACEHOLDER_PATTERNS:
            if pattern.search(raw_value):
                return SecretClassification.PLACEHOLDER

        # Check file path for documentation/test context
        for pattern in DOC_PATH_PATTERNS:
            if pattern.search(file_path):
                # Could still be real — check variable context too
                if self._context_confirms_doc(surrounding_context):
                    return SecretClassification.DOCUMENTATION_VALUE

        # Check variable name
        for pattern in TEST_VAR_PATTERNS:
            if variable_name and pattern.search(variable_name):
                return SecretClassification.TEST_CREDENTIAL

        # Check surrounding context
        context_lower = surrounding_context.lower()

        if any(w in context_lower for w in ["example", "sample", "demo", "placeholder", "todo"]):
            return SecretClassification.EXAMPLE

        if any(w in context_lower for w in [
            "# test", "// test", "/* test", "for testing", "test only",
            "mock", "fixture", "stub"
        ]):
            return SecretClassification.TEST_CREDENTIAL

        if any(w in context_lower for w in [
            "revoked", "expired", "rotated", "deactivated", "invalidated",
            "old key", "deprecated key", "no longer valid"
        ]):
            return SecretClassification.REVOKED_CREDENTIAL

        # Check commit message
        if commit_message:
            cm_lower = commit_message.lower()
            if any(w in cm_lower for w in ["example", "sample", "demo", "test", "template", "documentation"]):
                return SecretClassification.DOCUMENTATION_VALUE
            if any(w in cm_lower for w in ["remove secret", "revoke", "rotate", "cleanup"]):
                return SecretClassification.REVOKED_CREDENTIAL

        # Low-entropy check — very short or simple values are likely not real
        if len(raw_value) < 8:
            return SecretClassification.FAKE_CREDENTIAL

        # All-same-character check
        if len(set(raw_value.replace("-", "").replace("_", ""))) <= 2:
            return SecretClassification.FAKE_CREDENTIAL

        # If nothing triggered, it's unknown (could be real)
        return SecretClassification.UNKNOWN

    def _context_confirms_doc(self, context: str) -> bool:
        """Check if surrounding context confirms this is documentation."""
        doc_indicators = [
            "usage:", "example:", "how to", "tutorial", "getting started",
            "documentation", "readme", "# install", "```", "copy this",
            "replace with your", "set your own",
        ]
        context_lower = context.lower()
        return any(ind in context_lower for ind in doc_indicators)

    def extract_variable_name(self, line: str, secret_value: str) -> str:
        """Try to extract the variable name from the line containing the secret."""
        # Pattern: VAR_NAME = "secret" or VAR_NAME: "secret"
        idx = line.find(secret_value)
        if idx == -1:
            return ""
        prefix = line[:idx].rstrip().rstrip("=:\"' ")
        # Get last word as variable name
        parts = re.split(r'[\s,;({\[]+', prefix)
        return parts[-1] if parts else ""
