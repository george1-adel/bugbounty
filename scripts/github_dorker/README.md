# GitHub Dorker — Secret Discovery Tool

Production-grade GitHub reconnaissance and secret discovery for authorized Bug Bounty / VDP research.

## Architecture

```
scripts/github_dorker/
├── README.md                   # This file
├── main.py                     # CLI entry point & pipeline orchestrator
├── config.py                   # Token management, rate limits, configuration
├── github_client.py            # GitHub API client with token rotation
├── search.py                   # Search strategy & dork execution
├── dorks.py                    # Dork database (extracted from githubdork.md)
├── detector.py                 # Secret pattern detection & classification
├── context_analyzer.py         # Context analysis (placeholder/test/real)
├── ownership.py                # Repository & company ownership verification
├── freshness.py                # Age/freshness checking (≤3 years default)
├── git_history.py              # Git history analysis
├── dedup.py                    # Deduplication by repo/file/commit/fingerprint
├── reporter.py                 # Finding report generation (redacted output)
├── models.py                   # Data models (Finding, Candidate, etc.)
├── validators/                 # Provider-specific credential validators
│   ├── __init__.py
│   ├── base.py                 # Abstract validator interface
│   ├── aws.py                  # AWS credential validation
│   ├── github_token.py         # GitHub token validation
│   ├── google.py               # GCP/Google API key validation
│   ├── azure.py                # Azure credential validation
│   ├── stripe.py               # Stripe key validation
│   ├── slack.py                # Slack token validation
│   ├── twilio.py               # Twilio credential validation
│   └── generic.py              # Generic HTTP-based validation
└── tests/
    ├── __init__.py
    ├── test_detector.py         # Secret detection tests
    ├── test_context.py          # Context analysis tests
    ├── test_freshness.py        # Freshness filter tests
    ├── test_ownership.py        # Ownership classification tests
    ├── test_dedup.py            # Deduplication tests
    ├── test_redaction.py        # Secret redaction tests
    └── synthetic_data.py        # Synthetic test dataset
```

## Usage

```bash
# Set tokens via environment
export GITHUB_TOKEN_1="ghp_..."
export GITHUB_TOKEN_2="ghp_..."

# Or use a gitignored config file
echo 'GITHUB_TOKEN_1=ghp_...' > state/github_tokens.env

# Run full pipeline
python3 scripts/github_dorker/main.py \
    --target example.com \
    --company "Example Corporation" \
    --github-org example \
    --mode full

# Individual modes
python3 scripts/github_dorker/main.py --target example.com --mode recon
python3 scripts/github_dorker/main.py --target example.com --mode dork
python3 scripts/github_dorker/main.py --target example.com --mode secrets
python3 scripts/github_dorker/main.py --target example.com --mode validate
```

## Token Configuration

Tokens are loaded from environment variables (`GITHUB_TOKEN_1`, `GITHUB_TOKEN_2`, ...)
or from `state/github_tokens.env`. The tool automatically:

- Rotates to the next token when rate-limited
- Tracks remaining quota per token
- Avoids re-using exhausted tokens until they reset
- Never prints, logs, or includes tokens in any output

## Modes

| Mode | Description |
|------|-------------|
| `recon` | Discover repos, orgs, domains, GitHub assets for the target |
| `dork` | Execute dork queries from the knowledge base |
| `secrets` | Search specifically for sensitive credentials |
| `validate` | Validate previously discovered candidates |
| `full` | Complete pipeline: recon → dork → detect → own → fresh → validate → dedup → report |

## Pipeline

Every candidate passes through:

```
GitHub Search → Candidate Extraction → Secret Pattern Detection → Context Analysis
→ Repository Ownership Check → Company Relationship Check → Freshness Check (≤3 years)
→ Secret Classification → Safe Validation → Confidence Score → Final Finding
```

## Security

- **No full secrets in output** — redacted to `AKIA...XAMPLE` format
- **No destructive validation** — read-only API calls only
- **No token exposure** — tokens never appear in logs, reports, or errors
- **3-year freshness window** — old findings are filtered by default
- **Ownership verification** — every finding must be linked to the target
