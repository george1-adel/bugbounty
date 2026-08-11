---
name: virustotal_exposure
description: VirusTotal Endpoint & Exposure Analysis — automates VirusTotal reconnaissance on domains, subdomains, and IP ranges to discover historical URLs, endpoints, and subdomains. Normalizes and deduplicates endpoints, probes live status/titles/technologies with httpx, scores/ranks assets by sensitivity and path criticality, detects exposed credentials/secrets, JavaScript source maps, and debug pages, and generates structured report outputs in results/.
---

# VirusTotal Endpoint & Exposure Analysis

This reconnaissance skill automates the extraction and deep exposure analysis of historical endpoints, URLs, subdomains, and IP ranges indexed by VirusTotal. It transforms raw VirusTotal passive DNS and historical URL output into prioritized, actionable exposure intelligence.

---

## Workflow Overview

```text
Input domains / subdomains / IP ranges (subdomain.txt, all-IP-range.txt, or single target)
        ↓
VirusTotal Passive Reconnaissance (virustotal / virustotal2)
        ↓
URL & Endpoint Extraction & Normalization
        ↓
Deduplication & Fingerprinting (SHA-256 scheme+host+path+query)
        ↓
Safe HTTP Probing (httpx / urllib fallback: status, title, tech, server)
        ↓
Endpoint Criticality Scoring & Subdomain Ranking
        ↓
Sensitive-Data & Secret Exposure Analysis (regex patterns, JS source maps, debug traces)
        ↓
Security Finding Triage & Redaction
        ↓
Structured Outputs & Executive Summary (results/)
```

---

## Attack Surface & Input Formats

Supported inputs:
1. **Subdomain File**: `subdomain.txt` (list of subdomains / apex domains)
2. **IP Range File**: `all-IP-range.txt` (list of CIDRs, IPs, or host ranges)
3. **Single Target**: `example.com` or `1.2.3.4`

### Target Surfaces Scanned

- **Historical URLs & Endpoints**: Endpoints exposed in past scans, web crawlers, or third-party reports indexed by VirusTotal.
- **Critical Paths**:
  - Admin & Auth: `/admin`, `/administrator`, `/login`, `/signin`, `/auth`, `/oauth`
  - API & Documentation: `/api`, `/api/v1`, `/graphql`, `/swagger`, `/swagger-ui`, `/openapi`, `/openapi.json`, `/api-docs`
  - Debug & Monitoring: `/actuator`, `/debug`, `/console`, `/internal`, `/private`, `/staging`, `/dev`, `/test`, `/management`, `/metrics`, `/health`
- **Sensitive Configurations & Secrets**:
  - `.env`, `.env.local`, `config.json`, `settings.py`, `wp-config.php`, `web.config`
  - AWS Access Keys (`AKIA...`), GitHub Tokens (`ghp_...`), Google API Keys (`AIza...`), Slack/Stripe keys, JWTs
  - Private Key headers (`BEGIN RSA PRIVATE KEY`, `BEGIN OPENSSH PRIVATE KEY`)
- **JavaScript & Source Maps**:
  - `.js.map` files revealing original unminified source code, internal endpoints, and client-side credentials.

---

## Detection & Normalization Methodology

### 1. Dependency Handling
Before execution, verify local binary dependencies:
```bash
command -v virustotal
command -v virustotal2
command -v httpx
```
If binaries are missing, the skill reports missing dependencies gracefully without fabricating results.

### 2. URL Normalization Rules
Raw lines from VirusTotal output are parsed into structured components:
- `scheme` (`http` / `https`)
- `host` (domain or IP)
- `port` (80, 443, or custom)
- `path` (canonicalized path)
- `query` (query parameters)

Duplicates are collapsed based on a unique SHA-256 fingerprint while preserving path and query parameter variations (e.g., `/api` vs `/admin` vs `/graphql`).

### 3. Safe HTTP Probing
Endpoints are probed using safe, read-only GET/HEAD requests:
- Collects: HTTP Status Code, Title, Content-Type, Server header, Technologies (`-tech-detect`), Redirect location, Response size.
- **Strict Prohibition**: No destructive requests, form submissions, automated authentication, or file uploads.

---

## Exposure Scoring & Ranking Engine

Endpoints are scored dynamically based on multiple weighted heuristics:

| Signal | Score Adjustment | Reason |
|---|---|---|
| Exposed Confirmed Secret | +10 | AWS key, GitHub token, DB connection string detected |
| Exposed Security Config / Source Map | +8 | Public `.env`, `config.json`, `.js.map` file |
| API Docs / Swagger Title | +7 | Swagger UI or OpenAPI documentation in title |
| Critical Path Keyword | +6 | Path contains `/admin`, `/api`, `/graphql`, `/actuator`, `/debug` |
| High-Priority Subdomain | +5 | Host starts with `admin`, `api`, `auth`, `sso`, `staging`, `dev` |
| Auth/Access Boundary | +4 | HTTP 401 / 403 response status |
| Live Response | +3 | HTTP 200 OK response status |
| Medium-Priority Subdomain | +2 | Host starts with `app`, `backend`, `service`, `test`, `qa` |
| Technology Signal | +1 | Framework or technology identified by `httpx` |

### Priority Classifications:
- **`CRITICAL_REVIEW`** (Score ≥ 15)
- **`HIGH_PRIORITY`** (Score 10–14)
- **`MEDIUM_PRIORITY`** (Score 6–9)
- **`LOW_PRIORITY`** (Score 3–5)
- **`INFORMATIONAL`** (Score < 3)

---

## Secret Detection & Redaction

### Redaction Rules
Raw secrets are **NEVER** exposed in plain text in logs or reports:
- AWS Key: `AKIA...ABCD`
- GitHub Token: `ghp_...WXYZ`
- Generic Secret: `abc...xyz` or `[REDACTED]`

### Distinguishing Disclosure vs Vulnerability
- Generic server headers (`Server: nginx`) or plain HTTP status codes (`200 OK` on root) are **INFORMATIONAL**.
- Paths like `/api` are **high-interest targets**, NOT vulnerabilities.
- True security findings require high-confidence evidence (e.g., HTTP 200 on `.env` with credential assignments, public `.js.map` files, or exposed AWS keys).

---

## Output Structure

All execution output is organized cleanly inside the `results/` directory:

```text
results/
├── virustotal/
│   ├── raw.txt                       # Raw VirusTotal tool output
│   └── normalized.txt                # Extracted raw endpoint lines
├── endpoints/
│   ├── all.txt                       # All normalized URLs
│   ├── live.txt                      # Live reachable endpoints
│   └── prioritized.txt               # Endpoints ranked with scores & reasons
├── analysis/
│   ├── sensitive.txt                 # Exposed secrets and config matches
│   ├── technologies.txt              # Fingerprinted technologies by host
│   ├── interesting-assets.txt        # High-priority subdomains & hosts
│   └── potential-findings.json       # Formal security findings in JSON
└── report/
    └── summary.md                    # Executive markdown summary report
```

---

## False Positives

Before creating a finding, check every one of these:

- **Placeholder / Example Values** — AWS example keys (`AKIAIOSFODNN7EXAMPLE`), generic test
  tokens (`sk_test_12345`), strings like `YOUR_API_KEY_HERE`, `CHANGE_ME`, `xxxxxxxxxxxxxxxx`.
- **Public-by-Design Keys** — Stripe publishable keys (`pk_live_`), Google Maps embed keys that
  are intentionally client-side; determine whether the key has meaningful privileges before
  reporting.
- **Generic Server Banners** — `Server: nginx` or `X-Powered-By: Express` are informational, not
  vulnerabilities.
- **Path Existence ≠ Vulnerability** — `/api`, `/admin`, `/graphql` returning 200 is a
  reconnaissance signal, not a confirmed security issue by itself.
- **404/403 Pages** — An endpoint returning 403 or 404 is a useful recon signal but not an
  exposure. Do not report access-denied pages as findings.
- **CDN / WAF Noise** — Cloudflare, Akamai, or Fastly error pages with generic titles; these
  reflect infrastructure, not application-level exposure.
- **Duplicate Source Content** — The same content served on multiple paths (e.g. `/` and
  `/index.html`) should be collapsed, not reported twice.

---

## Impact

A confirmed finding from VirusTotal exposure analysis typically indicates:

- **Sensitive File Exposure** — public `.env`, `config.json`, `wp-config.php` files leaking
  database credentials, API keys, or internal infrastructure details.
- **Source Map Leakage** — public `.js.map` files revealing unminified application source code,
  internal API endpoints, environment variables, and feature flags.
- **Credential Discovery** — hardcoded AWS keys, GitHub tokens, Stripe live keys, or database
  connection strings in publicly accessible responses.
- **Debug / Stack Trace Exposure** — server error responses leaking internal filesystem paths,
  framework versions, and service names that aid further exploitation.
- **API Surface Enumeration** — Swagger UI, OpenAPI, or GraphQL introspection endpoints revealing
  undocumented internal/admin API methods.
- **Historical Endpoint Resurrection** — old or forgotten endpoints from VirusTotal's historical
  data that still respond and may have weaker security controls than current production paths.

---

## Reporting Notes

Each finding must include:

```
Title:              [Type of Exposure] at [Host]
Asset:              [Domain / IP]
URL:                [Full URL]
Category:           Information Disclosure / Hardcoded Secrets / API Exposure / etc.
Evidence:           [What was detected and how — without full secret]
Why It Matters:     [Real-world impact statement]
Confidence:         CONFIRMED / HIGH / MEDIUM / LOW / INFORMATIONAL
Potential Impact:   [What an attacker could do]
Recommended Step:   [What to verify or fix]
```

**Redaction is mandatory** — never include full secrets. Use `AKIA...ABCD`, `ghp_...WXYZ`, or
`[REDACTED]`.

**Distinguish information from vulnerability** — a finding classified as `INFORMATIONAL` (e.g.
technology fingerprinting) must NOT be presented at the same severity as a `CONFIRMED` secret
exposure.

---

## References & Tools

- Helper Tool: `scripts/virustotal_exposure/main.py`
- VirusTotal CLI: `virustotal` / `virustotal2` — key(s) in `state/virustotal.env` (gitignored:
  `VT_API_KEY`, `VT_API_KEY_2`); export/configure before running, never print the key
- HTTP prober: `httpx` (resolved from PATH; installed on the VPS — run the probing there, it's
  many requests over the metered local link)

---

Supporting files for this reconnaissance skill live alongside this README:

- `scripts/` — the `virustotal_exposure` Python tool (also at `scripts/virustotal_exposure/`)
  with normalization, probing, analysis, prioritization, and reporting pipeline
