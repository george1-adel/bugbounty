"""
Unit tests for virustotal_exposure suite.
"""

import sys
import unittest
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from virustotal_exposure.normalizer import EndpointNormalizer
from virustotal_exposure.models import NormalizedEndpoint, ProbeResult, SensitivityClass
from virustotal_exposure.analyzer import ExposureAnalyzer
from virustotal_exposure.prioritizer import Prioritizer


class TestVTExposure(unittest.TestCase):

    def setUp(self):
        self.normalizer = EndpointNormalizer()
        self.analyzer = ExposureAnalyzer()
        self.prioritizer = Prioritizer()

    def test_normalization_dedup(self):
        lines = [
            "http://example.com",
            "https://example.com/",
            "https://example.com:443",
            "http://example.com/api/v1",
        ]
        all_eps = []
        for line in lines:
            all_eps.extend(self.normalizer.normalize_line(line))
        unique = self.normalizer.deduplicate(all_eps)
        self.assertTrue(len(unique) >= 2)

    def test_aws_secret_detection(self):
        text = 'aws_key = "AKIAIOSFODNN7EXAMPLE" # test key'
        exposures = self.analyzer.analyze_content(text)
        # AKIAIOSFODNN7EXAMPLE is placeholder -> should be filtered
        self.assertEqual(len(exposures), 0)

        real_text = 'aws_key = "AKIA1234567890ABCDEF"'
        exposures_real = self.analyzer.analyze_content(real_text)
        self.assertEqual(len(exposures_real), 1)
        self.assertEqual(exposures_real[0].redacted_value, "AKIA...CDEF")

    def test_prioritization_scoring(self):
        ep = NormalizedEndpoint(raw_input="https://admin.example.com/api/v1", scheme="https", host="admin.example.com", path="/api/v1")
        probe = ProbeResult(endpoint=ep, status_code=200, title="Swagger UI", is_live=True)
        scored = self.prioritizer.score_endpoint(ep, probe, [])

        self.assertTrue(scored.score >= 10)
        self.assertIn(scored.priority.value, ["CRITICAL_REVIEW", "HIGH_PRIORITY"])


if __name__ == "__main__":
    unittest.main()
