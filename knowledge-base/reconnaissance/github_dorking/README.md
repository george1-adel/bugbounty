---
name: github_dorking
description: GitHub reconnaissance and secret discovery — searches GitHub Code Search using dorking queries to find exposed credentials, API keys, private keys, database passwords, and configuration files in target-related repositories. Validates ownership, freshness (≤3 years), and credential activity through safe non-destructive API calls.
---

# GitHub Dorking / Secret Discovery

GitHub dorking is the practice of using GitHub's advanced search operators to find sensitive
information accidentally exposed in public repositories. Developers push credentials, forget to
remove them, and think they're gone — but GitHub indexes everything, including old commits. With
targeted search queries, exposed secrets from years ago can be surfaced in minutes.

This skill combines **Code Search dorking**, **secret pattern detection**, **ownership
verification**, **freshness filtering**, and **safe credential validation** into a single
pipeline optimised for high-confidence findings rather than maximum result volume.

---

## Attack Surface

Where to look — these are the surfaces GitHub dorking targets:

- **Organization repositories** (`org:<name>`) — the company's official GitHub org; most direct
  and highest-signal source
- **Employee/contractor personal repos** (`user:<name>`) — code pushed to personal accounts that
  references company infrastructure, domains, or credentials
- **Domain/brand mentions** (`"example.com"`) — any public code that references the target's
  domain, subdomains, internal hostnames, Atlassian/Okta/Jira/ServiceNow instances
- **Email domain references** (`"@example.com"`) — internal tooling configs, scripts, CI
  pipelines that embed company email addresses alongside credentials
- **Configuration files** — `.env`, `config.json`, `settings.py`, `wp-config.php`,
  `application.properties`, `docker-compose.yml`, `.htpasswd`, `.pgpass`, `.s3cfg`
- **Credential files** — `.git-credentials`, `.netrc`, `.npmrc`, `.dockercfg`, `id_rsa`,
  `id_dsa`, `.pem`, `.ppk`, `shadow`, `passwd`
- **Shell history** — `.bash_history`, `.sh_history`, `.zsh_history` (commands with inline
  passwords/tokens)
- **CI/CD artifacts** — `.travis.yml`, `Jenkinsfile`, `.github/workflows/*.yml`, deployment
  configs with embedded secrets
- **Package metadata** — `package.json`, `composer.json`, `Gemfile`, `requirements.txt` that
  reference private registries with auth tokens
- **Recovery/backup codes** — `github-recovery-codes.txt`, `gitlab-recovery-codes.txt`,
  `discord_backup_codes.txt`

### Secret types targeted

```
AWS credentials (AKIA..., secret keys)
GCP API keys (AIza...), service account JSON
Azure client secrets, connection strings
GitHub tokens (ghp_, gho_, ghu_, github_pat_)
GitLab tokens (glpat-)
Slack tokens (xoxb-, xoxp-), webhook URLs
Discord tokens
Stripe keys (sk_live_, pk_live_)
Twilio credentials (SK...)
SendGrid API keys (SG....)
Firebase keys
JWT secrets
OAuth client_secret values
Private keys (RSA, OpenSSH, PGP, EC)
Database passwords and connection strings (MySQL, PostgreSQL, MongoDB)
SMTP/mail passwords
Heroku, Datadog, Cloudflare, DigitalOcean, NPM, PyPI tokens
Hardcoded passwords in config files
Webhook secrets
```

---

## Detection Techniques

### 1. GitHub Search operators

These are the building blocks for all dorks:

| Operator | What it does | Example |
|----------|-------------|---------|
| `filename:` | Search by file name | `filename:.env` |
| `extension:` | Filter by file type | `extension:json` |
| `path:` | Search within a file path | `path:config` |
| `org:` | Limit to a GitHub org | `org:targetcompany` |
| `user:` | Limit to a specific user | `user:johndoe` |
| `repo:` | Limit to one specific repo | `repo:company/project` |
| `language:` | Filter by code language | `language:python` |
| `in:file` | Search inside file content | `password in:file` |
| `in:path` | Search within file paths | `secret in:path` |
| `NOT` | Exclude noise (capital) | `NOT www.example NOT test` |

Combine them freely — that's where the power comes from.

### 2. Search strategy order

Execute searches in this priority to maximise signal and minimise API quota waste:

1. **Organization-specific** — `org:<github_org>` scoped queries (highest signal)
2. **Repository-specific** — known repos by name
3. **Company-domain** — `"example.com"` combined with secret keywords
4. **Product/service** — internal infrastructure patterns (`corp.example`, `jira.example`,
   `example.atlassian`)
5. **Secret-pattern** — credential regex patterns across broader search space

### 3. NOT filter technique (from source methodology)

When results are noisy, progressively filter:
```
"bugcrowd.com" password                           → 5K results
"bugcrowd.com" NOT www.bugcrowd password           → 2K results
"bugcrowd.com" NOT www.bugcrowd NOT test.bugcrowd  → 1K results
```

### 4. Language-scoped searching

For large targets with many results, filter by language:
```
"target.com" password language:bash
"target.com" password language:python
"target.com" password language:ruby
"target.com" password language:java
"target.com" password language:php
```

### 5. Translated/localised keywords

For targets in non-English regions, use keywords in the local language (Russian, Italian, etc.)
— developers often write comments and variable names in their native language.

### 6. Infrastructure-adjacent targets

Don't just search the main domain. Also search:
```
"target.atlassian" password
"target.okta" password
"corp.target" password
"jira.target" password
"target.onelogin" password
"target.service-now" password
```

### 7. Employee correlation via LinkedIn

When a GitHub user is found with target-related code, verify their employment:
```
# Google dork to cross-reference
"employee_name" "company_name" linkedin
# GitHub user recon
user:<username> https://
user:<username> linkedin
```

---

## Exploitation & Validation

### The full validation pipeline

Every candidate must pass through this pipeline before becoming a finding:

```
GitHub Search
    ↓
Candidate Extraction (regex pattern match)
    ↓
Context Analysis (placeholder? test? example? documentation?)
    ↓
Repository Ownership Check (belongs to target?)
    ↓
Company Relationship Check (DIRECTLY_RELATED / LIKELY_RELATED / UNCERTAIN / UNRELATED)
    ↓
Freshness Check (≤3 years from current date)
    ↓
Git History Analysis (when introduced? removed? rotated?)
    ↓
Secret Classification (real? fake? revoked? third-party?)
    ↓
Safe API Validation (read-only, non-destructive only)
    ↓
Confidence Score
    ↓
Final Finding
```

### Safe credential validation

The goal is to establish whether a credential is `ACTIVE`, `INACTIVE`, `REVOKED`, `INVALID`, or
`UNKNOWN` — **not to exploit it**.

**Use only:**
- Read-only endpoints
- Identity/status/whoami endpoints
- Token introspection
- Non-destructive metadata queries

**Never:**
- Create, delete, or modify resources
- Send messages or charge cards
- Access customer data
- Change account settings

Provider-specific safe endpoints:

| Provider | Safe endpoint | Method |
|----------|--------------|--------|
| AWS | `sts get-caller-identity` | returns account ID only |
| GitHub | `GET /user` | returns username only |
| Stripe | `GET /v1/balance` | read-only balance check |
| Slack | `POST auth.test` | returns workspace/user info |
| Google | Custom Search API probe | returns validity status |

If validation requires privileged access, classify as `ACTIVE_BUT_NOT_SAFE_TO_VALIDATE` and
explain why active validation was intentionally limited.

### Secret redaction

**Never output complete secrets.** Redact to:
```
AKIA...XAMPLE
sk_live_...klmn
[REDACTED]
```

Use SHA-256 fingerprints internally for deduplication.

---

## False Positives

Before creating a finding, check every one of these:

- **Placeholder values** — `YOUR_API_KEY_HERE`, `CHANGE_ME`, `EXAMPLE_KEY`, `<API_KEY>`,
  `xxxxxxxx`, `000000000000`
- **Test credentials** — `sk_test_`, `pk_test_`, variables named `test_key`, `mock_secret`
- **Documentation examples** — AWS example keys (`AKIAIOSFODNN7EXAMPLE`,
  `wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY`), code samples in READMEs/tutorials
- **Revoked/rotated credentials** — commit messages mentioning "remove secret", "rotate key",
  surrounding comments saying "revoked" or "expired"
- **Third-party credentials** — a Stripe key inside the target's repo that actually belongs to
  npm, Google, AWS, or another customer
- **Public identifiers** — publishable keys (`pk_live_`), public API keys that are not secrets
- **Ancient exposure** — secrets older than the freshness window (default 3 years)
- **File context** — files in `test/`, `spec/`, `fixtures/`, `mocks/`, `examples/`, `docs/`,
  `sample/`, `demo/`, `tutorial/` directories
- **Low-entropy values** — very short strings, all-same-character strings

A high-quality run should prefer **10 high-confidence findings** over **1,000 noisy matches**.

---

## Impact

A confirmed finding from GitHub dorking typically allows:

- **Unauthorized cloud access** — AWS/GCP/Azure credentials granting access to infrastructure,
  S3 buckets, databases, compute instances
- **Account takeover** — exposed tokens for GitHub, Slack, Discord, or internal services
- **Financial exposure** — live Stripe/PayPal/Square keys enabling payment operations
- **Data exfiltration** — database connection strings or credentials exposing customer data
- **Lateral movement** — internal infrastructure credentials enabling pivot into corporate
  networks
- **Supply chain compromise** — NPM/PyPI tokens allowing malicious package publication

---

## Reporting Notes

For each high-confidence finding, the report must include:

```
Title:                      Exposed [Type] in [Repository]
Secret Type:                AWS Access Key / GitHub Token / etc.
Repository:                 company/project
File:                       config/production.env
Line:                       12
Commit:                     abc123def (short SHA)
First Seen:                 2025-04-10
Last Seen:                  2026-07-22
Target Relationship:        DIRECTLY_RELATED / LIKELY_RELATED
Provider:                   AWS / GitHub / Stripe / etc.
Validation Status:          ACTIVE / INACTIVE / REVOKED / UNKNOWN
Confidence:                 CRITICAL / HIGH / MEDIUM / LOW
Recommended Severity:       Critical / High / Medium

Impact:
  [What the credential grants access to]

Evidence:
  [How it was verified — without including the full secret]

Redacted Secret:
  AKIA...XAMPLE
```

**Do NOT include the full secret in the report.** Enough evidence to prove the finding, without
unnecessarily exposing the credential.

Separate confirmed findings from **Manual Review** candidates. Findings that passed some but not
all pipeline checks should go under a separate "Needs Manual Review" section.

---

## References

- Source methodology: `knowledge-base/reconnaissance/githubdork.md` (Orwa Atyat's GitHub dorking
  methodology, tips, and dork collection)
- GitDorker tool: https://github.com/obheda12/GitDorker
- Gitleaks: https://github.com/gitleaks/gitleaks
- TruffleHog: https://github.com/trufflesecurity/trufflehog
- GitHub Dorks collection: https://github.com/techgaun/github-dorks/blob/master/github-dorks.txt
- Akash Ghosh write-up on GitHub dorking for bug bounty
- GitHub Code Search documentation: https://docs.github.com/en/search-github/searching-on-github/searching-code

---

Supporting files for this reconnaissance skill live alongside this README:

- `wordlists/` — dork keyword lists, secret variable names, sensitive file names
- `payloads/` — curated dork query templates organized by category
- `scripts/` — the `github_dorker` Python tool (also at `scripts/github_dorker/`) with detection,
  validation, and reporting pipeline
