"""
Deduplication — avoid reporting the same secret multiple times.
"""

from __future__ import annotations

from .models import SecretCandidate, Finding


class Deduplicator:
    """Deduplicate findings by secret fingerprint, repo, file, and commit."""

    def __init__(self):
        self._seen_fingerprints: set[str] = set()
        self._seen_repo_file: set[str] = set()

    def is_duplicate(self, candidate: SecretCandidate) -> bool:
        """Check if a candidate is a duplicate."""
        # Check by fingerprint (same secret value)
        if candidate.fingerprint in self._seen_fingerprints:
            return True

        # Check by repo + file (same location)
        repo_file_key = f"{candidate.repository}:{candidate.file_path}"
        if repo_file_key in self._seen_repo_file:
            # Same file — might have different secrets, so check fingerprint
            if candidate.fingerprint in self._seen_fingerprints:
                return True

        return False

    def add(self, candidate: SecretCandidate) -> None:
        """Mark a candidate as seen."""
        self._seen_fingerprints.add(candidate.fingerprint)
        repo_file_key = f"{candidate.repository}:{candidate.file_path}"
        self._seen_repo_file.add(repo_file_key)

    def is_finding_duplicate(self, finding: Finding) -> bool:
        """Check if a finding is a duplicate."""
        return finding.fingerprint in self._seen_fingerprints

    def add_finding(self, finding: Finding) -> None:
        """Mark a finding as seen."""
        self._seen_fingerprints.add(finding.fingerprint)

    def deduplicate_findings(self, findings: list[Finding]) -> list[Finding]:
        """Remove duplicate findings, keeping the highest confidence one."""
        by_fingerprint: dict[str, Finding] = {}
        for f in findings:
            key = f.fingerprint
            if key not in by_fingerprint:
                by_fingerprint[key] = f
            else:
                existing = by_fingerprint[key]
                # Keep higher confidence
                conf_order = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "FALSE_POSITIVE"]
                if conf_order.index(f.confidence.value) < conf_order.index(existing.confidence.value):
                    by_fingerprint[key] = f
        return list(by_fingerprint.values())

    @property
    def stats(self) -> dict:
        return {
            "unique_fingerprints": len(self._seen_fingerprints),
            "unique_repo_files": len(self._seen_repo_file),
        }
