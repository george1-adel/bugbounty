"""
CLI entry point & pipeline orchestrator for GitHub Secret Discovery.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import TokenManager
from .context_analyzer import ContextAnalyzer
from .dedup import Deduplicator
from .detector import SecretDetector
from .dorks import get_dorks_for_mode
from .freshness import FreshnessChecker
from .git_history import GitHistoryAnalyzer
from .github_client import GitHubClient
from .models import (
    Confidence,
    Finding,
    FindingVerdict,
    PipelineStats,
    SecretCandidate,
    SecretClassification,
    TargetConfig,
    TargetRelationship,
    ValidationStatus,
)
from .ownership import OwnershipVerifier
from .reporter import FindingReporter
from .search import SearchStrategy
from .validators import get_default_registry

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("github_dorker")


def run_pipeline(target: TargetConfig, mode: str = "full") -> tuple[list[Finding], PipelineStats]:
    """Execute the end-to-end secret discovery pipeline."""
    stats = PipelineStats()

    # 1. Token Manager & Client Setup
    tm = TokenManager()
    client = GitHubClient(tm)
    validator_registry = get_default_registry()
    detector = SecretDetector()
    context_analyzer = ContextAnalyzer()
    ownership_verifier = OwnershipVerifier(target)
    freshness_checker = FreshnessChecker(max_age_years=target.max_age_years)
    git_analyzer = GitHistoryAnalyzer()
    deduplicator = Deduplicator()
    reporter = FindingReporter()

    strategy = SearchStrategy(client, target)

    # Mode 1: Recon mode
    if mode == "recon":
        logger.info(f"Running Recon mode for target '{target.domain or target.github_org}'...")
        recon_data = strategy.run_recon()
        print("\n--- RECON SUMMARY ---")
        if recon_data.get("org_info"):
            print(f"Org Name: {recon_data['org_info'].get('name')}")
            print(f"Public Repos: {recon_data['org_info'].get('public_repos')}")
        print(f"Org Repos Found: {len(recon_data.get('org_repos', []))}")
        print(f"Related Repos Found: {len(recon_data.get('related_repos', []))}")
        stats.api_calls_made = client.request_count
        return [], stats

    # Search Phase
    logger.info(f"Executing search in mode '{mode}'...")
    raw_results = strategy.run_dorks(mode=mode)
    stats.queries_executed = strategy.queries_executed
    stats.raw_results = len(raw_results)

    candidates: list[SecretCandidate] = []

    # Extraction Phase
    logger.info(f"Extracting secret candidates from {len(raw_results)} results...")
    for res in raw_results:
        # Fetch file content if available
        content = client.get_file_content(res.repository, res.file_path, ref=res.commit_sha)
        if content:
            detected = detector.detect(content)
            for pattern, value, line_num in detected:
                cand = SecretCandidate(
                    raw_value=value,
                    secret_type=pattern.secret_type,
                    pattern_name=pattern.name,
                    repository=res.repository,
                    file_path=res.file_path,
                    html_url=res.html_url,
                    line_number=line_num,
                    commit_sha=res.commit_sha,
                    surrounding_context=content[max(0, line_num * 30 - 150) : line_num * 30 + 150],
                    query_source=res.query,
                )
                candidates.append(cand)

    stats.candidates_extracted = len(candidates)

    findings: list[Finding] = []

    # Processing Pipeline for each Candidate
    for cand in candidates:
        # Context Analysis
        var_name = context_analyzer.extract_variable_name(cand.surrounding_context, cand.raw_value)
        classification = context_analyzer.classify(
            cand.raw_value,
            file_path=cand.file_path,
            surrounding_context=cand.surrounding_context,
            variable_name=var_name,
        )

        if classification in (
            SecretClassification.PLACEHOLDER,
            SecretClassification.EXAMPLE,
            SecretClassification.FAKE_CREDENTIAL,
            SecretClassification.DOCUMENTATION_VALUE,
        ):
            stats.false_positives += 1
            continue

        stats.after_context_filter += 1

        # Ownership Verification
        repo_info = client.get_repo_info(cand.repository)
        ownership = ownership_verifier.verify(
            cand.repository,
            repo_info=repo_info,
            file_content=cand.surrounding_context,
            file_path=cand.file_path,
        )

        if ownership.relationship == TargetRelationship.UNRELATED:
            continue

        stats.after_ownership_filter += 1

        # Git History & Freshness
        commits = client.get_commits_for_file(cand.repository, cand.file_path)
        history = git_analyzer.analyze(commits, secret_value=cand.raw_value, file_path=cand.file_path)

        freshness = freshness_checker.check(
            repo_created=repo_info.get("created_at") if repo_info else None,
            file_last_modified=history.get("last_modified"),
            commits=commits,
        )

        if not freshness.is_within_window:
            continue

        stats.after_freshness_filter += 1

        # Safe Validation
        if mode in ("full", "validate"):
            val_status, val_evidence = validator_registry.validate(cand.raw_value, cand.secret_type)
        else:
            val_status, val_evidence = ValidationStatus.UNKNOWN, "Validation skipped in this mode."

        if val_status == ValidationStatus.ACTIVE:
            stats.validated += 1

        # Scoring & Confidence
        conf = Confidence.HIGH_CONFIDENCE
        verdict = FindingVerdict.PROBABLY_REPORTABLE

        if val_status == ValidationStatus.ACTIVE and ownership.relationship in (TargetRelationship.DIRECTLY_RELATED, TargetRelationship.LIKELY_RELATED):
            conf = Confidence.CRITICAL_CONFIDENCE
            verdict = FindingVerdict.REPORTABLE
        elif val_status == ValidationStatus.REVOKED or val_status == ValidationStatus.INVALID:
            conf = Confidence.LOW_CONFIDENCE
            verdict = FindingVerdict.FALSE_POSITIVE
        elif ownership.relationship == TargetRelationship.UNCERTAIN:
            conf = Confidence.MEDIUM_CONFIDENCE
            verdict = FindingVerdict.NEEDS_MANUAL_REVIEW

        # Build Finding
        finding = Finding(
            title=f"Exposed {cand.secret_type.value} in {cand.repository}",
            secret_type=cand.secret_type,
            repository=cand.repository,
            file_path=cand.file_path,
            line_number=cand.line_number,
            commit_sha=cand.commit_sha,
            first_seen=freshness.secret_introduced,
            last_seen=freshness.secret_last_seen,
            relationship=ownership.relationship,
            provider=cand.secret_type.value.split(" ")[0],
            validation_status=val_status,
            confidence=conf,
            classification=classification,
            verdict=verdict,
            impact=f"Potential unauthorized access to {cand.secret_type.value} resource.",
            evidence=val_evidence,
            redacted_secret=cand.redacted_value,
            fingerprint=cand.fingerprint,
            recommended_severity="High" if conf in (Confidence.CRITICAL_CONFIDENCE, Confidence.HIGH_CONFIDENCE) else "Medium",
            freshness=freshness,
            ownership=ownership,
            _raw_value=cand.raw_value,
        )

        if not deduplicator.is_finding_duplicate(finding):
            deduplicator.add_finding(finding)
            findings.append(finding)

    stats.after_dedup = len(findings)
    stats.api_calls_made = client.request_count

    return findings, stats


def main():
    parser = argparse.ArgumentParser(description="GitHub Secret Discovery & Dorking Tool")
    parser.add_argument("--target", required=True, help="Target domain (e.g. example.com)")
    parser.add_argument("--company", help="Company name (e.g. Example Corp)")
    parser.add_argument("--github-org", help="Target GitHub Organization")
    parser.add_argument("--mode", choices=["recon", "dork", "secrets", "validate", "full"], default="full", help="Discovery mode")
    parser.add_argument("--max-age", type=int, default=3, help="Maximum secret age in years (default: 3)")

    args = parser.parse_args()

    target_config = TargetConfig(
        domain=args.target,
        company=args.company or "",
        github_org=args.github_org or "",
        max_age_years=args.max_age,
    )

    findings, stats = run_pipeline(target_config, mode=args.mode)

    reporter = FindingReporter()
    summary = reporter.generate_summary(findings, stats)
    print(summary)


if __name__ == "__main__":
    main()
