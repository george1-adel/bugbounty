"""
Unit test suite for GitHub Dorker pipeline components.
"""

import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from github_dorker.models import TargetConfig, TargetRelationship, SecretCandidate, SecretType, Finding
from github_dorker.detector import SecretDetector
from github_dorker.context_analyzer import ContextAnalyzer
from github_dorker.freshness import FreshnessChecker
from github_dorker.ownership import OwnershipVerifier
from github_dorker.dedup import Deduplicator
from github_dorker.tests.synthetic_data import SYNTHETIC_CANDIDATES


class TestGitHubDorker(unittest.TestCase):

    def setUp(self):
        self.detector = SecretDetector()
        self.context_analyzer = ContextAnalyzer()
        self.freshness_checker = FreshnessChecker(max_age_years=3)
        self.target = TargetConfig(
            domain="example.com",
            company="Example Corp",
            github_org="example-corp",
            email_domains=["example.com"],
        )
        self.ownership_verifier = OwnershipVerifier(self.target)
        self.deduplicator = Deduplicator()

    def test_detector_aws_key(self):
        content = 'aws_access_key_id = "AKIA1234567890ABCDEF"'
        detected = self.detector.detect(content)
        self.assertTrue(len(detected) > 0)
        pattern, val, line = detected[0]
        self.assertEqual(val, "AKIA1234567890ABCDEF")

    def test_detector_github_token(self):
        content = 'TOKEN="ghp_1234567890abcdefghijklmnopqrstuvwxyz"'
        detected = self.detector.detect(content)
        self.assertTrue(len(detected) > 0)
        pattern, val, line = detected[0]
        self.assertEqual(pattern.secret_type, SecretType.GITHUB_TOKEN)

    def test_context_analyzer_placeholder(self):
        cls = self.context_analyzer.classify("YOUR_API_KEY_HERE")
        self.assertEqual(cls.value, "PLACEHOLDER")

    def test_context_analyzer_example(self):
        cls = self.context_analyzer.classify("AKIAIOSFODNN7EXAMPLE")
        self.assertEqual(cls.value, "EXAMPLE")

    def test_context_analyzer_stripe_test(self):
        cls = self.context_analyzer.classify("sk_test_1234567890abcdef")
        self.assertEqual(cls.value, "TEST_CREDENTIAL")

    def test_freshness_within_window(self):
        recent_date = (datetime.now(timezone.utc) - timedelta(days=100)).strftime("%Y-%m-%dT%H:%M:%SZ")
        freshness = self.freshness_checker.check(commit_date=recent_date)
        self.assertTrue(freshness.is_within_window)

    def test_freshness_outside_window(self):
        old_date = (datetime.now(timezone.utc) - timedelta(days=4 * 365)).strftime("%Y-%m-%dT%H:%M:%SZ")
        freshness = self.freshness_checker.check(commit_date=old_date)
        self.assertFalse(freshness.is_within_window)

    def test_ownership_direct_org(self):
        info = self.ownership_verifier.verify("example-corp/backend-service")
        self.assertEqual(info.relationship, TargetRelationship.DIRECTLY_RELATED)

    def test_ownership_unrelated(self):
        info = self.ownership_verifier.verify("some-random-user/unrelated-repo")
        self.assertEqual(info.relationship, TargetRelationship.UNRELATED)

    def test_redaction(self):
        cand = SecretCandidate(raw_value="AKIA1234567890ABCDEF")
        redacted = cand.redacted_value
        self.assertNotIn("AKIA1234567890ABCDEF", redacted)
        self.assertTrue(redacted.startswith("AKIA..."))

    def test_deduplication(self):
        cand1 = SecretCandidate(raw_value="AKIA1234567890ABCDEF", repository="repo1", file_path="config.py")
        cand2 = SecretCandidate(raw_value="AKIA1234567890ABCDEF", repository="repo2", file_path="other.py")

        self.assertFalse(self.deduplicator.is_duplicate(cand1))
        self.deduplicator.add(cand1)
        self.assertTrue(self.deduplicator.is_duplicate(cand2))


if __name__ == "__main__":
    unittest.main()
