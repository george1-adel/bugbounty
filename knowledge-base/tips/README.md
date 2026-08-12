---
name: tips
description: A running collection of small, user-curated bug-bounty tips (gathered from social media / the field). tips-agent reads this file for every engagement and tries the applicable tips against the target. Not a structured methodology — a grab-bag of quick, high-signal tricks that don't belong to one vuln class.
---

# Tips

George drops small field tips here as he collects them (from Twitter/X, write-ups, talks, etc.).
`tips-agent` reads this file on every engagement and **tries the ones that apply** to the current
target's surface — the quick tricks that don't fit neatly into one vulnerability class's file.

This file is **the user's own content** — add tips freely, in any words. Keep each one short. A light
format that helps the agent act on it (optional, use what fits):

```
- <the tip, in one line> — applies when: <where/trigger it's relevant> — try: <the concrete thing to do>
```

Example of the *format* only (replace with your real tips):

```
- <short trick> — applies when: <this kind of endpoint/param/header exists> — try: <the request/step>
```

Guidance the agent follows when using these:
- Only try a tip whose trigger actually exists on this target; skip the rest and say so.
- Stay in scope; heavy/outbound tips (fuzzing, mass requests, OOB) run on the VPS, not locally.
- A hit is a **candidate** — hand it back for validation, don't file it directly.

---

## Tips

Curated from the user's collection (field tips from bug-bounty researchers). Try only the ones whose
trigger exists on the target; heavy/dork/OOB steps run on the VPS / via dorks-agent.

### Filter / encoding bypass
- **Payload blocked (403/WAF)? base64-encode the value.** `?f=etc/passwd`→403 but the base64
  `?f=L2V0Yy9wYXNzd2Q=`→200. Works across LFI/SQLi/SSTI/XSS — try other encodings too.
- **XSS via HTML-entity-encoded `javascript:`**: `url=%26%2302java%26%23115cript:alert(document.domain)`
  (also in `../vulnerabilities/xss/payloads/waf_probes.txt`).

### Endpoints / wordlists
- **Don't strip image endpoints — screenshot them for PII.** Most hunters drop `.jpg/.png`; instead:
  `grep -Ei '\.(jpg|jpeg|png)$' endpoints.txt | httpx -mc 200 | gowitness file -f -`, inspect for
  passports/IDs/receipts, then **remove the filename from the path → directory listing**.
- **Add `/.env.example` to the env wordlist** — served when `.env` isn't.
- **`/robots.txt`→404? try `/robots.txt.dist`** — often downloads the real file.
- **API `internal` route trick** — `/api/v4/users/<id>`→403 but `/api/v4/internal/users/<id>`→200.
- **Path case-sensitivity** — `.../phpmyadmin/setup/index.php`→301 but `.../phpMyAdmin/setup/index.php`
  →200. Always try case variations on paths (also `phpMyAdmin` vs `phpmyadmin`).
- **phpLDAPadmin** — add `phpldapadmin/index.php`; try default login; XSS at
  `domain/phpldapadmin/cmd.php` and `domain/cmd.php`.
- **Edit nuclei templates for alt paths** — e.g. `phpmyadmin-setup.yaml` (`/pma/setup/index.php`) also
  hits `/admin/pma/setup/index.php`; and an `/assets/env.js` disclosure template.

### Injection
- **SQLi on unexpected endpoints** — e.g. `sitemap.xml?offset=…`; try injection in non-obvious params.
  Ready sleep payloads (pg/mysql/aspx/graphql) in
  `../vulnerabilities/sql_injection/payloads/sleep_payloads.txt`.

### Services / misc
- **Werkzeug debug console = RCE** — if Werkzeug debug is on, hit `/console` →
  `import os; os.listdir('/')`.
- **Coupon/discount leaks** — `cat waybackurls.txt | grep -i coupon` → public discount codes.
- **Salesforce** — `target.my.salesforce.com` may leak passwords; login then a 2FA-bypass angle.

### OSINT / 3rd-party (unauthorized access = easy P1s)
- **OTX Associated URLs** — `otx.alienvault.com/indicator/domain/<domain>` → "Associated URLs" (show
  100) → hunt exposed/unauthorized endpoints.
- **3rd-party workspaces (Slack/Google) → unauth access / ATO.** Find invite/signup/reset links via
  the `third_party_workspaces` dork category; invalid Slack invite often redirects to
  `<company>.slack.com` → enumerate that subdomain (Wayback/OTX). Bugs: workspace access (PII),
  account takeover.
- **Google services hunting** — `sites|docs|groups|drive|mail|spreadsheets[0-8].google.com/a/<domain>/`
  → groups (emails/creds), sheets (PII/edit), drive (backups). Dorks in the `google_workspaces` category.
- **Exposed `.git`** — `git_exposure` dork category.
- **Mobile APK mining** — `apkleaks -f app.apk` → URIs/endpoints/secrets.
- **GitHub creds regex** — `ssh://.*:.*@.*target\.com`, `ftp://.*:.*@.*target\.com`.

### JS analysis / source maps
- **Source maps are a goldmine — unpack them, then static-analyze the TS.** applies when: a JS bundle
  ships (or leaks) a `//# sourceMappingURL=….map` (Angular/Next/React apps often expose them) — try:
  `sourcemapper -url https://t/app.js.map -output ./src` (or `-jsurl https://t/app.js` to follow the
  `sourceMappingURL`, or `-dir maps/` for a folder) to reconstruct the original TypeScript tree, then
  run `metis` over that source for hardcoded secrets / dangerous sinks / auth logic. (`arm/metis`,
  `denandz/sourcemapper` — both on the VPS, see `../methodology/agent_tooling.md`. Complements
  `jsluice`, which mines the minified bundle directly. Intigriti tip.)

### Supply chain
- **Dependency Confusion → RCE (P1).** From JS analysis (`jsluice`), collect internal **npm** package
  names referenced in the app's JS; check if any is **unclaimed on npm**; if so, claim it
  (`npm init` → `npm publish --access public`) with a **benign OOB-callback** PoC in `package.json`
  (never destructive) → dependency-confusion RCE. Authorized targets only.

