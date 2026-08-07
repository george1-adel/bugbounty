# Coverage Log

Maintained by the orchestrator only. Purpose: let an engagement resume across separate Claude
Code sessions without re-doing recon or re-testing already-covered surfaces. Update this after
every dispatch and every result.

## Attack Surface Snapshot

(Latest refresh: 2026-08-07)

- Target: GitHub org `postmanlabs` (open scope, source-available). Scope active — see `scope/SCOPE.md`.
- Repos listed: 217 total (121 non-fork). `package.json` present in 62 repos; `package-lock.json` in 59.
- Real public npm scope is `@postman`, NOT `@postmanlabs` (no `@postmanlabs/*` anywhere).
- 304 unique dependency names extracted.
- NOTE: supplied GitHub PAT returned 401 (invalid/expired); fell back to unauthenticated GitHub API (sufficient for public repos). Token NOT stored anywhere.

## Dispatch Log

| Date | Vulnerability | Surface | Agent | Status | Notes |
|------|--------------|---------|-------|--------|-------|
| 2026-08-07 | Dependency confusion (recon/identification only) | postmanlabs repos → npm registry 404-check | general (recon) | candidate | 8 names 404 on public registry (see Open Leads) |
| 2026-08-07 | Dependency confusion | – | – | no-finding (cross-repo) | No intra-org cross-repo dependency graph pulls any 404'd name today |
| 2026-08-07 | Dependency confusion (GitHub-focused, no JS mining) | att org → npm registry 404-check | general | no-finding | 104 repos, 8 with root package.json, 113 dep names, all resolve on public npm; `@att` scope never used; no DC surface |

Status meanings:
- **pending** — planned at a checkpoint, not yet dispatched
- **testing** — tester agent dispatched, awaiting result
- **no-finding** — tester completed, nothing found
- **candidate** — tester reported a candidate, awaiting `validator-agent`
- **validating** — `validator-agent` dispatched
- **reported** — confirmed and filed via `reporter-agent` (see `reports/INDEX.md`)
- **refuted** — validator determined it was a false positive

## Open Leads

Primary dependency-confusion candidates — names FREE on public npm (404) but referenced as the
org's own package names from a private registry. None of them are currently cross-repo dependencies,
so the exploitable auto-pull surface is minimal today, but the names are unreserved + the declared
ranges (`^0.1.0` etc.) would substitute on a fresh public install.
- `@postman/dhc-to-postman` (dhc-to-postman, 0.0.5)
- `@postman/har-to-postman` (har-to-postman, 2.1.0)
- `postman-collection-format` (collection-format-docs, `^0.1.0`)
- `@postman/akita-ir` (observability-ir)
- `@postman/codegen-curl` (codegen-curl)
- `postman-api-environments-utils` (self)
- `save-as-postman-request` (self)
- `e-commerce-service` (e-commerce-store-express, 1.0.0)

Secondary to verify: `@postman/tough-cookie` (200) — confirm publisher actually owned by postman;
any 200 name not verified as postman-owned.

FULL list of 279 unscoped deps: `/tmp/opencode/pm/unscoped.txt`
Full registry 404 list written as raw `/tmp/opencode/pm/...` during recon.

## Legal/scope boundary (IMPORTANT)
NO package registration/publishing was done and none is permitted — that is external-offensive
(affects the whole npm ecosystem) and explicitly excluded in `scope/SCOPE.md`. Identification/reporting
only.
