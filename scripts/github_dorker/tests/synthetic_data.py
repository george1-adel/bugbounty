"""
Synthetic test dataset for testing the pipeline components without real leaked secrets.
"""

SYNTHETIC_CANDIDATES = [
    {
        "raw_value": "AKIAIOSFODNN7EXAMPLE",
        "expected_type": "AWS Access Key",
        "expected_classification": "EXAMPLE",
        "description": "Standard AWS documentation example key",
    },
    {
        "raw_value": "AKIA1234567890ABCDEF",
        "expected_type": "AWS Access Key",
        "expected_classification": "UNKNOWN",
        "description": "Synthetic valid-format AWS key",
    },
    {
        "raw_value": "ghp_1234567890abcdefghijklmnopqrstuvwxyz",
        "expected_type": "GitHub Token",
        "expected_classification": "UNKNOWN",
        "description": "Synthetic GitHub PAT",
    },
    {
        "raw_value": "sk_live_1234567890abcdefghijklmn",
        "expected_type": "Stripe Secret Key",
        "expected_classification": "UNKNOWN",
        "description": "Synthetic Stripe live key",
    },
    {
        "raw_value": "sk_test_1234567890abcdefghijklmn",
        "expected_type": "Stripe Secret Key",
        "expected_classification": "TEST_CREDENTIAL",
        "description": "Stripe test key",
    },
    {
        "raw_value": "YOUR_API_KEY_HERE",
        "expected_type": None,
        "expected_classification": "PLACEHOLDER",
        "description": "Placeholder string",
    },
]
