"""
Repository and company ownership verification.
"""

from __future__ import annotations

import re
from typing import Optional

from .models import TargetConfig, TargetRelationship, OwnershipInfo


class OwnershipVerifier:
    """Determines whether a finding is related to the target company."""

    def __init__(self, target: TargetConfig):
        self.target = target
        self._target_patterns = self._build_patterns()

    def _build_patterns(self) -> list[re.Pattern]:
        """Build regex patterns from target identifiers."""
        patterns = []
        for ident in self.target.all_identifiers():
            if len(ident) >= 3:  # Avoid matching very short strings
                patterns.append(re.compile(re.escape(ident), re.IGNORECASE))
        return patterns

    def verify(
        self,
        repo_full_name: str,
        repo_info: Optional[dict] = None,
        file_content: str = "",
        file_path: str = "",
    ) -> OwnershipInfo:
        """
        Verify whether a repository/finding belongs to the target.
        """
        info = OwnershipInfo()
        evidence: list[str] = []

        # Parse repo owner/org
        parts = repo_full_name.split("/")
        if len(parts) == 2:
            info.repo_owner = parts[0]
            info.repo_org = parts[0]

        # --- Check 1: Direct org match ---
        if self.target.github_org:
            if info.repo_org.lower() == self.target.github_org.lower():
                info.is_company_org = True
                evidence.append(f"Repository belongs to target org '{self.target.github_org}'")

        # --- Check 2: Repo owner matches known users ---
        if info.repo_owner.lower() in [u.lower() for u in self.target.github_users]:
            evidence.append(f"Repository owned by known target user '{info.repo_owner}'")

        # --- Check 3: Repo in known repos list ---
        if repo_full_name.lower() in [r.lower() for r in self.target.known_repos]:
            evidence.append(f"Repository '{repo_full_name}' is in known repos list")

        # --- Check 4: Repository metadata ---
        if repo_info:
            desc = (repo_info.get("description") or "").lower()
            homepage = (repo_info.get("homepage") or "").lower()

            for pattern in self._target_patterns:
                if pattern.search(desc):
                    info.description_mentions_target = True
                    evidence.append(f"Repository description mentions target")
                    break

            if self.target.domain and self.target.domain.lower() in homepage:
                info.domain_match = True
                evidence.append(f"Repository homepage matches target domain")

            # Check org info
            owner = repo_info.get("owner", {})
            owner_type = owner.get("type", "")
            if owner_type == "Organization" and self.target.github_org:
                if owner.get("login", "").lower() == self.target.github_org.lower():
                    info.is_company_org = True

            # Check topics
            topics = repo_info.get("topics", [])
            for pattern in self._target_patterns:
                for topic in topics:
                    if pattern.search(topic):
                        evidence.append(f"Repository topic '{topic}' matches target")
                        break

        # --- Check 5: File path references ---
        for pattern in self._target_patterns:
            if pattern.search(file_path):
                evidence.append(f"File path references target")
                break

        # --- Check 6: File content references ---
        if file_content:
            content_sample = file_content[:5000]  # Don't scan massive files
            domain_mentions = 0
            for pattern in self._target_patterns:
                matches = pattern.findall(content_sample)
                domain_mentions += len(matches)
            if domain_mentions >= 3:
                evidence.append(f"File content has {domain_mentions} references to target")
            elif domain_mentions >= 1:
                evidence.append(f"File content mentions target ({domain_mentions}x)")

        # --- Check 7: Email domain match ---
        if self.target.email_domains:
            for email_domain in self.target.email_domains:
                if email_domain.lower() in (file_content or "").lower():
                    info.email_match = True
                    evidence.append(f"File references target email domain '@{email_domain}'")
                    break

        # --- Classify relationship ---
        info.evidence = evidence
        info.relationship = self._classify(info, evidence)
        return info

    def _classify(self, info: OwnershipInfo, evidence: list[str]) -> TargetRelationship:
        """Classify the relationship based on evidence strength."""
        score = 0

        if info.is_company_org:
            score += 10  # Very strong signal
        if info.domain_match:
            score += 5
        if info.email_match:
            score += 4
        if info.description_mentions_target:
            score += 3
        if info.readme_mentions_target:
            score += 3

        # Count other evidence
        score += len(evidence)

        if score >= 10:
            return TargetRelationship.DIRECTLY_RELATED
        elif score >= 5:
            return TargetRelationship.LIKELY_RELATED
        elif score >= 2:
            return TargetRelationship.UNCERTAIN
        elif score >= 1:
            return TargetRelationship.UNCERTAIN
        else:
            return TargetRelationship.UNRELATED
