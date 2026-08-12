---
name: information_disclosure
description: Information disclosure detection, exploitation, and validation — unintended exposure of internal, technical, or user data via client-side code, exposed files, DVCS/source maps, over-exposing APIs, error/debug output, and differential oracles
---

# Information Disclosure

Information disclosure is the application exposing data — internal, technical, or user — to a
party that shouldn't have access to it. It spans four broad shapes:

1. **Secret leakage** — API keys, tokens, credentials, or private keys reachable in client-side
   code, exposed config files, or version-control artifacts left on the web root.
2. **Data over-exposure** — an API returning more fields than the client needs (OWASP
   API3:2023, Broken Object Property Level Authorization). The frontend filters them; the
   response still carries them, and the response is interceptable.
3. **Technical leakage** — stack traces, SQL fragments, internal paths, framework versions,
   debug endpoints, and verbose response headers.
4. **Inference / oracles** — the application not returning the data directly, but behaving
   differently enough (status code, response length, timing, `ETag`) that existence or state can
   be enumerated.

**The rule that governs severity for this whole class: each disclosure is mostly worth what it
chains to.** A version number enables CVE targeting, a server path enables LFI, an internal IP
becomes an SSRF target, an API schema reveals an undocumented endpoint for auth bypass, and a SQL
error confirms injection plus the DB type. Standalone information disclosure is rarely critical —
leaked *credentials* and leaked *PII* are the two exceptions that stand on their own.

## Attack Surface

**Client-side code** — anything the browser is served is public by definition:
- JavaScript bundles and inline `<script>` blocks (hardcoded API keys, tokens, internal
  hostnames, feature flags)
- HTML source (comments, embedded config objects, `data-` attributes)
- **Source maps** (`.js.map`) deployed to production — these carry the original, unminified
  source, and often the environment variables baked in at build time (`NEXT_PUBLIC_*` and
  equivalents)
- Versioned static assets that reveal the exact framework/CMS version

**Exposed files on the web root:**
- Environment/config: `.env`, `.env.local`, `.env.production`, `.env.staging`, `config.json`,
  `config.yml`, `settings.py`, `settings.php`, `wp-config.php`, `web.config`, `app.config`
- Credential files: `.aws/credentials`, `.docker/config.json`
- Server info: `phpinfo.php`
- Backups/dumps: `backup.zip`, `backup.sql`, `dump.sql`, `db.sql`, `database.sql`, `export.sql`,
  `site.tar.gz`, `backup.tar.gz`
- Dependency manifests: `composer.lock`, `package-lock.json`, `yarn.lock` — a full inventory of
  component versions, which is direct input for `dependency-cve-agent`

**DVCS exposure** — `/.git/HEAD`, `/.git/config`, `/.svn/entries`, `/.hg/store/`. The prize isn't
the current tree, it's the *history*: credentials committed early and "removed" later are still in
every clone.

**API responses (over-exposure)** — the highest-yield modern surface:
- Profile/self endpoints (`GET /users/me`) returning fields the UI never renders
- List endpoints returning full objects per item instead of a summary projection
- **Nested user objects** embedded in unrelated resources — `/orders` (buyer/seller profile),
  `/comments` (author profile), `/reviews` (reviewer details), `/transactions` (counterparty),
  `/team/members`
- Search/autocomplete endpoints returning full records when only a display name is needed
- Export/download features (CSV, report generation) that skip the masking the UI applies
- Paginated responses — later pages may carry different (richer) field sets than page 1
- Admin/log-viewing endpoints echoing raw log lines that contain credentials or tokens

**GraphQL** — the client picks the fields, so any field on the type is reachable unless
field-level authorization exists. Introspection enumerates the whole `User` type, including
`passwordHash`-style attributes the REST layer would never have exposed.

**Error and debug output:**
- Stack traces (file paths, line numbers, framework version), SQL errors (table/column names, DB
  type), deserialization errors (class names, serialization format), template errors (template
  paths, engine)
- Debug endpoints and dashboards: `/debug`, `/__debug__`, `/debugbar`, `/_debug_toolbar`,
  `/.well-known/debug`, `/actuator`, `/actuator/info`, `/actuator/env`, `/actuator/health`,
  plus health/status pages generally
- Verbose response headers: `X-Debug-Token`, `X-Debug-Info`, `Server`, `X-Powered-By`,
  `X-Request-Id`, `X-Correlation-Id`, `X-Backend-Server`, `X-Runtime`, `X-Version`,
  `X-Build-Version`
- Account-existence-revealing messages ("User with email X already exists") on
  registration/reset flows

**Transport & storage:**
- Plain-HTTP endpoints, missing HTTP→HTTPS redirect, missing HSTS
- Mixed content — `http://` resources pulled into an HTTPS page
- `ws://` (unencrypted) WebSockets where `wss://` is expected
- Sensitive values in query strings — URLs land in browser history, server logs, proxy logs, and
  the `Referer` header (`/login?username=admin&password=secret`, `/api/data?ssn=...`)
- Form `action` attributes on sensitive forms pointing at an HTTP URL
- Browser storage: `localStorage` / `sessionStorage` holding tokens, PII, or card data;
  IndexedDB and Cache Storage holding cached API responses with PII; cookies carrying sensitive
  values directly
- Missing `autocomplete="off"` on password/card/SSN inputs
- Missing `Cache-Control: no-store` on authenticated/sensitive pages, so responses land in
  browser and proxy caches

**Differential oracles** — the app leaks by *behaving* differently:
- Status code per object id (`404` vs `403` vs `200`)
- Response length delta for existing vs non-existing objects
- Response timing delta (blind enumeration when status and length are normalized)
- `ETag` / `304` presence as an existence signal

## Detection Techniques

Work outside-in: passive/static sources first (they cost nothing and often end the hunt), then
active probing, then the inference-based oracles.

**1. Quick error sweep.** Hit a handful of paths designed to break routing and grep for leakage
keywords in one pass — this tells you within seconds whether the target has verbose errors at all:

```bash
for path in "/nonexistent" "/%00" "/.." "/error" "/debug"; do
  curl --max-time 30 --connect-timeout 10 -sk "https://target.com$path" \
    | grep -iE "stack|trace|exception|error|warning|debug|line [0-9]+" | head -5
done
```

**2. Scan client-side code for secrets.** Enumerate the JS files referenced by the page, fetch
each, and grep for both keyword patterns (`api_key`, `secret`, `token`, `password`, …) and
high-confidence provider formats (`AKIA…`, `AIza…`, `sk_live_…`, `ghp_…`, `xox[bpsa]-…`). The
full regex set lives in `payloads/secret_regex_patterns.md`; `scripts/scan_js_secrets.sh`
automates the crawl-and-grep. Do the same grep against the HTML source itself.

**3. Probe for exposed files, DVCS, and backups.** Walk the candidate list in
`wordlists/sensitive_files.txt` recording status codes, then the DVCS paths, then the backup
patterns. `scripts/probe_exposed_files.sh` does this and prints only the hits. Status `200` is a
lead, not a finding — see False Positives.

**4. Harvest source maps.** Grep the page (and each JS file) for `.js.map` references, download
them, and unpack `sourcesContent` back into real files
(`scripts/extract_sourcemap.js`). Then grep the extracted tree for build-time environment
variables and embedded secrets:

```bash
curl --max-time 30 --connect-timeout 10 -sk "https://target.com" | grep -Eo '[^"\s]+\.js\.map' | sort -u
grep -r "NEXT_PUBLIC_" extracted_files/ | cut -d= -f1 | sort -u
```

**5. Enumerate what the API actually returns.** For every interesting endpoint, recursively
extract *all* field names (including nested objects and array elements — top-level `keys()` is
how over-exposure gets missed). `scripts/api_response_audit.py` implements the recursive field
extractor plus the sensitive-pattern and sensitive-field-name scan in one pass; the field-name
list is `wordlists/sensitive_response_fields.txt` and the value patterns are in
`payloads/secret_regex_patterns.md`.

Also diff the *same* resource across contexts:
- **Public vs authenticated** — `curl … /api/users/1 | jq 'keys'` with and without the token
- **Role vs role** — as a regular user, check whether `role`, `permissions`, or admin-only fields
  come back
- **UI vs API** — record the fields the frontend actually renders for a screen, subtract them
  from the fields the endpoint returns; the remainder is the over-exposure

**6. Check the nested-object endpoints specifically.** Orders, comments, reviews, transactions,
and team listings are where a full `User` object gets embedded without a projection. Grep those
responses for `password_hash`, `last_login_ip`, `mfa_enabled`, `phone_number`, `date_of_birth`,
`ssn`, `internal_notes`, `salary`, `address`.

**7. GraphQL over-fetch.** Introspect the sensitive types to list every available field, mark the
ones matching the sensitive-field list, then attempt a query that selects them. Queries are in
`payloads/graphql_overfetch_queries.md`. A successful response with no `errors` is direct proof
there's no field-level authorization.

**8. Force errors and read the debug surface.** Send malformed and boundary input to endpoints
(`?id='`, `{"username":null}`, `q=%00`, `/users/invalid-id-format`, `/users/-1`, `/users/0`,
a POST with a structurally wrong body) and check the response for stack traces, tracebacks, SQL
text, or internal paths — see `payloads/error_trigger_inputs.txt`. Separately, enumerate the
debug-endpoint list in `wordlists/debug_endpoints.txt` and dump the response headers looking for
the debug/version header set.

**9. Transport, storage, and caching checks.**
- `curl -sI http://target.com/` — does it redirect to HTTPS? Is `Strict-Transport-Security` set?
- Grep the page for `http://` resource URLs (mixed content) and `ws://` endpoints
- Check the login form's `action` attribute uses HTTPS
- Check `Set-Cookie` attributes on the auth response
- Check sensitive inputs (`password`, `credit`, `ssn`, `card`) for a missing `autocomplete="off"`
- Loop the sensitive pages (`/account/profile`, `/api/users/me`, `/transactions`, `/billing`) and
  read `Cache-Control` — anything without `no-store` is cacheable
- In DevTools → Application: inspect Local Storage, Session Storage, IndexedDB, Cache Storage,
  and cookies for tokens, PII, or card data

**10. Test masking and redaction.** Where the app *does* return sensitive data legitimately,
check it's redacted: card numbers should render as `**** **** **** 4242`, SSN as `***-**-6789`,
and password hashes should never appear at all. Check the export/download path separately from
the UI path — CSV exports commonly skip the masking layer.

**11. Differential oracles (last, because they're the noisiest).** Iterate an id range recording
status code, then response size, then total time; `scripts/differential_oracle.sh` runs all three
plus the `ETag` variant. Treat the result as a *statistical* signal, not a boolean.

**12. Version and technology discovery.** Pull versions from static asset paths, generator
strings, framework markers in the HTML, and the dependency manifests above. This output feeds
`dependency-cve-agent` and `technology-agent` rather than standing as a finding on its own.

## Exploitation & Validation

### Exposed `.git` → full source and history

`200` on `/.git/HEAD` is only a lead. Prove it by pulling the repository and mining it:

```bash
# Confirm real git data is served, not an SPA catch-all
curl --max-time 30 --connect-timeout 10 -sk "https://target.com/.git/HEAD"     # expect: ref: refs/heads/...
curl --max-time 30 --connect-timeout 10 -sk "https://target.com/.git/config"

# Pull it down
git-dumper https://target.com/.git /tmp/target-repo

# Mine the working tree AND the history
trufflehog filesystem /tmp/target-repo
gitleaks detect --source /tmp/target-repo -v
```

What tends to be in there: AWS access keys, database connection strings, third-party API keys
(Google, Stripe, Twilio, SendGrid), private SSH keys, JWT signing secrets, OAuth client secrets,
SMTP credentials. A JWT signing secret is the highest-impact single item — it turns into token
forgery, which is account takeover.

Where a public repository is in authorized scope, the same scanners run against it directly
(`trufflehog github --org <org>`, `gitleaks detect --source <repo-url> -v`). Coordinate with
`github-dork-agent`, which owns that surface, rather than duplicating it.

### Source maps → original source and build-time secrets

Download the `.js.map` and write each entry of `sourcesContent` back to its `sources` path
(`scripts/extract_sourcemap.js`). Validation bar: the extracted tree must contain identifiable
application source — component files, API client modules, business logic — not just the webpack
bootstrap. Then grep for embedded environment variables; framework-prefixed public vars
(`NEXT_PUBLIC_*` and equivalents) routinely carry Supabase/Firebase/analytics keys that were
assumed safe because they're "public."

### API over-exposure → demonstrating it

The proof is the intercepted raw response, side by side with the rendered UI. Capture:
- The full response body with the excess fields visible
- The count: "UI shows 4 fields, API returns 23"
- The named sensitive fields, grouped per endpoint
- Confirmation the fields are *not* rendered anywhere in the client

Escalation to state explicitly when it applies: **over-exposure combined with a BOLA/IDOR issue
turns "sensitive fields for my own account" into "sensitive fields for every account."** Hand that
combination to `idor-agent` rather than testing it here.

### Leaked credentials → validating without abusing them

A leaked key is only a finding if it's live and belongs to the target. Validate ownership and
freshness with the minimum safe call the provider offers (an identity/whoami-style read), never a
write, never anything that moves money or data. If validation would itself be destructive or
out-of-scope, report the leak with its provenance and let the program rotate — do not "prove"
impact by using the credential.

### Chaining catalog — what each disclosure feeds

| Disclosure | Chains to |
|---|---|
| Framework/CMS version | CVE lookup → `dependency-cve-agent` / `technology-agent` |
| Server filesystem path | LFI / path traversal → `path-traversal-agent` |
| Internal IP or hostname | SSRF target → `ssrf-agent` |
| API schema / undocumented endpoint | Auth bypass, BFLA → `bfla-agent` |
| Dependency version (lock files) | Supply-chain / known-CVE → `dependency-cve-agent` |
| Build-time env vars (`NEXT_PUBLIC_*`) | Direct API key / Supabase / Firebase access |
| SQL error text | SQL injection confirmation + DB type → `sqli-agent` |
| Object-existence oracle | User/tenant enumeration, then IDOR → `idor-agent` |

Chain the disclosure before reporting wherever the chain is in scope — the chained finding is the
report, and the disclosure is its first step.

### Verification bar before calling anything a finding

1. The error message contains **actionable internal data** — file path, SQL query, framework
   version — not just the word "error".
2. Source map extraction produced **real source files**, not just webpack bootstrap.
3. A differential oracle **consistently** separates existing from non-existing resources across
   repeated samples.
4. A leaked config file contains **credentials, API keys, or connection strings** — not generic
   settings.
5. `.git` exposure serves **actual repository data**, verified by fetching an object, not just a
   `200` on the path.
6. For over-exposure: the excess fields are present in the **raw response** and confirmed absent
   from the rendered UI.

## False Positives

- **Generic error pages.** "An error occurred" with no detail is not a finding. The finding is the
  *content* of the error, not the fact that an error happened.
- **`200` on `/.git/HEAD` from an SPA catch-all.** A single-page app that returns `index.html` for
  every unmatched path will return `200` for every DVCS path you try. Check the *body*, and
  confirm real git structure, before reporting.
- **Stripped or empty source maps.** Some build pipelines ship a `.js.map` whose `sourcesContent`
  is null or contains only the bundler runtime. Verify extracted content before reporting.
- **Differential oracles are statistical.** Response size and timing vary with load, caching, and
  network. Confirm with at least three samples per class before treating a delta as a signal.
- **Version disclosure alone is usually LOW.** A `Server:` or `X-Powered-By` header on its own
  gets triaged as informational by most programs. It becomes a finding when chained to a
  matching, exploitable CVE.
- **Checking only top-level fields.** `jq 'keys'` on the root object misses sensitive data nested
  inside child objects and array elements — that's a false *negative* rather than a positive, and
  it is the most common way real over-exposure gets missed.
- **Only testing page 1 of a paginated endpoint.** Later pages sometimes serialize a different
  (richer) object shape.
- **Assuming HTTPS solves it.** TLS protects data in transit from a network observer; it does
  nothing about data the server willingly hands to an authenticated client that shouldn't see it.
- **"Public" keys that really are public.** Publishable/anon keys (e.g. a Stripe publishable key,
  a Google Maps browser key) are designed to ship client-side. They become a finding only when
  over-permissioned or when the key is a *secret* variant — check which one you actually found
  before claiming it.
- **Placeholder/example credentials.** `AKIAIOSFODNN7EXAMPLE`, `sk_test_…`, dummy values in
  documentation snippets, and rotated dead keys are not findings. Validate before reporting.

## Impact

- **Credential compromise** — leaked API keys, database connection strings, private keys, JWT
  signing secrets, OAuth client secrets, or SMTP credentials give direct access to the target's
  infrastructure and third-party accounts. A JWT signing secret means token forgery, i.e. account
  takeover of any user.
- **PII / regulated-data exposure** — SSNs, dates of birth, phone numbers, addresses, payment
  data, and health records disclosed through API over-exposure or unmasked exports. This is the
  compliance-relevant impact (GDPR, PCI DSS, HIPAA).
- **Authentication material exposure** — password hashes in API responses enable offline
  cracking; session identifiers and refresh tokens enable direct session hijacking.
- **Source code and business logic disclosure** — via `.git` or source maps, giving an attacker
  the same view of the application a developer has, including undocumented endpoints and
  validation logic to route around.
- **Enumeration** — differential oracles and account-existence messages let an attacker build a
  valid user/object list, which is the input for credential stuffing, targeted phishing, and IDOR.
- **Amplification of every other class** — see the chaining catalog above. This is the impact that
  matters most often: information disclosure is usually the first step of the real finding, not
  the finding itself.

Standard mappings: OWASP **A02:2021 — Cryptographic Failures** for sensitive data exposure, and
OWASP **API3:2023 — Broken Object Property Level Authorization** for API over-exposure.

## Reporting Notes

**Severity, in practice.** Score by what the disclosed data enables, never by the fact of
disclosure:
- *Critical* — live credentials with production access, password hashes, unmasked PII at scale,
  source code with secrets via `.git`
- *High* — API keys with meaningful permissions, financial identifiers (routing numbers, partial
  SSN), source maps carrying working service keys
- *Medium* — internal identifiers, internal IPs/hostnames, stack traces with paths and queries,
  account-existence oracles
- *Low / informational* — version banners, generic debug headers, technology fingerprints with no
  matching CVE

**Non-negotiable evidence:**
- The exact location — full URL, plus file and line number for a client-side leak (e.g.
  `/static/app.js` line 342), or the commit hash for a git-history leak
- The raw response or file content with the sensitive material visible (redact the secret itself
  in the report body; keep the unredacted proof in the engagement workspace)
- For over-exposure: the field-by-field excess list per endpoint, with the count
- For a leaked credential: the validation result proving it is live and belongs to the target,
  obtained via a read-only call
- For an oracle: the sample set showing the consistent delta, not a single request pair

**Write-up mistakes to avoid:**
- Reporting a `200` status as the finding instead of the disclosed content
- Reporting a version banner with no CVE correlation and calling it High
- Bundling every leak on the target into one report — separate reports per distinct disclosure
  with distinct impact, so triage can act on each
- Failing to state the chain, when the chain is what makes it severe
- Pasting live secrets unredacted into the report body

**Remediation guidance for `reporter-agent`'s fix section** (adapt to what's actually applicable):
1. Remove hardcoded secrets from client-side code; proxy those calls through the backend
2. **Rotate every exposed credential immediately** — this is the first remediation step, before
   anything structural, because the disclosure has already happened
3. Remove `.git` (and other DVCS directories), backups, and config files from the web root; block
   them at the web server/CDN layer as defense in depth
4. Stop deploying source maps to production, or restrict them to authenticated internal access
5. Implement server-side response filtering — DTOs/view models returning only client-needed
   fields; per-role serialization where roles see different fields
6. Add GraphQL field-level authorization, or per-endpoint response schemas, so field selection
   can't reach sensitive attributes
7. Mask sensitive values (card, SSN) at the serialization layer, including in export paths
8. Add `Cache-Control: no-store, no-cache, must-revalidate` (plus `Pragma: no-cache`) to
   authenticated and sensitive responses
9. Return generic error messages to clients; log the detail server-side only. Disable debug
   toolbars, `/actuator`-style endpoints, and verbose version headers in production
10. Enforce TLS on all endpoints, redirect HTTP→HTTPS, and enable HSTS; move sensitive parameters
    out of query strings into the request body
11. Normalize responses (status, length, timing) on existence checks to close enumeration oracles
12. Add secret scanning (trufflehog / gitleaks) to CI/CD so the next one is caught pre-merge

## References

- OWASP A02:2021 — Cryptographic Failures:
  `https://owasp.org/Top10/A02_2021-Cryptographic_Failures/`
- OWASP API Security Top 10 — API3:2023, Broken Object Property Level Authorization
- OWASP Web Security Testing Guide — information disclosure / sensitive data testing
- `trufflehog` — `https://github.com/trufflesecurity/trufflehog` (secrets across git repos,
  filesystems, cloud storage)
- `gitleaks` — `https://github.com/gitleaks/gitleaks` (git repository secret scanning)
- `git-dumper` — downloading an exposed `.git` directory from a web server
- `testssl.sh` — TLS/SSL configuration assessment
- `SecretFinder` — JavaScript analysis for exposed API keys and tokens
- `Retire.js` — detecting JS libraries with known vulnerabilities
- Tooling for response analysis: Caido/Burp (response comparison), `mitmproxy` (scriptable
  response inspection), OWASP ZAP passive scanner, `jq`, `httpx`
- Source material this file was organized from (author's own skill collection, not copied into
  this repo): `testing-for-sensitive-data-exposure` (SKILL.md + `references/api-reference.md`),
  `exploiting-excessive-data-exposure-in-api` (SKILL.md + `references/api-reference.md`), and
  `hunt-information-disclosure` (SKILL.md) — originally at
  `/home/OFFA/Desktop/information_disclosure_skills.md`

---

Supporting files for this vulnerability class live alongside this README:

- `wordlists/` — `sensitive_files.txt` (env/config/credential/backup/DVCS paths to probe),
  `debug_endpoints.txt` (debug, actuator, and status endpoints), `sensitive_response_fields.txt`
  (field names that should never appear in an API response), `debug_headers.txt` (verbose
  response headers to check for)
- `payloads/` — `secret_regex_patterns.md` (provider secret formats + PII detection regexes),
  `error_trigger_inputs.md` (malformed input designed to produce verbose errors),
  `graphql_overfetch_queries.md` (introspection + sensitive-field selection queries)
- `scripts/` — `scan_js_secrets.sh` (crawl JS from a page and grep for secrets),
  `probe_exposed_files.sh` (status-code sweep over the sensitive-file wordlist),
  `extract_sourcemap.js` (unpack `sourcesContent` from a `.js.map`),
  `api_response_audit.py` (recursive field extraction + sensitive pattern/field scan + UI-vs-API
  diff), `differential_oracle.sh` (status/size/timing/ETag oracles over an id range)

`information-disclosure-agent` reads this file first, then checks these three directories and uses
whatever it finds directly via `Bash`. Anything that loops over a large id range or a full
wordlist is a heavy operation — run it on the VPS
(`knowledge-base/methodology/agent_tooling.md`), not the local link.
