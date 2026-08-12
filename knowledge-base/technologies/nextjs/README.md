---
name: nextjs
description: Next.js (a.k.a. NextJS) — the React SSR/SSG framework. technology-agent is pointed here when recon fingerprints Next.js on the target. Covers version-specific CVEs (middleware auth bypass, RSC Flight RCE, SSRF in Image/Middleware/Server Actions), route/Server-Action enumeration, and config misconfigurations.
---

# Next.js (React framework — SSR / SSG / App Router)

Next.js is a React framework offering SSR, SSG, API routes, middleware, image optimization, and —
in modern versions — the App Router with React Server Components (RSC) and Server Actions. It's
complex and extremely widely deployed (~13M weekly npm downloads), which makes both its
**framework-specific attack surface** and its **version-specific CVEs** high-value. **Version is
everything here** — almost every serious issue below is gated to a version range, so fingerprint the
exact Next.js (and, for RSC issues, `react-server-dom-*`) version before testing.

> This skill is organized from a provided source (HackTricks Next.js + Intigriti SSRF research +
> the referenced CVE advisories). Test only in-scope targets; several techniques below are
> destructive or high-impact (RCE, cache poisoning) — confirm scope and stop at proof.

## Fingerprint / Confirm It's Really This

Next.js is easy to confirm from passive signals; get the version too:

- **`/_next/` asset paths** in HTML — `/_next/static/...`, and App Router chunks under
  `/_next/static/chunks/app/`.
- **`buildId`** printed in the root HTML (`"buildId":"..."`, often near the bottom) and in the
  `<script>` src `/_next/static/<buildId>/...`.
- **`/_next/image?url=...`** endpoint present → the Image component is in use.
- **`Next-Action` request header** on POSTs and **`text/x-component`** responses → App Router +
  Server Actions / RSC Flight in use.
- **`x-nextjs-prerender`** / `x-nextjs-*` response headers, and `x-powered-by: Next.js` when not
  stripped.
- **Version**: correlate `buildId`, JS bundle contents, `package.json`/lockfiles if any are exposed,
  and (for RSC) the `react-server-dom-webpack|parcel|turbopack` version — this is what decides which
  CVEs apply. A build below a patch line (see each CVE) is the high-value case.

## Technology-Specific Attack Surface

Surface that exists *because* it's Next.js — look for these specifically:

- **`/_next/image`** — image-optimization proxy with a `url=` parameter → SSRF candidate.
- **`/_next/static/<buildId>/_buildManifest.js`** — enumerates every prerendered route (no brute
  force needed) when static export is on.
- **Server Actions** — all POSTs land on a shared endpoint, distinguished by the `Next-Action`
  hash header. Hidden, powerful functions (`deleteUserAccount`, `transferFunds`, …) hide here.
- **`middleware.ts` / `proxy.ts`** — runs server-side before requests; common home of auth
  enforcement (bypass surface) and of header-forwarding SSRF / reflection.
- **API routes** — `app/api/**/route.ts` (App Router) or `pages/api/*` (older). CORS is often set
  here or in middleware.
- **RSC / Flight endpoints** — anything streaming `text/x-component`; the deserializer is the RCE /
  DoS / source-disclosure surface.
- **Compiled server artifacts** reachable via any path-traversal / download / LFI endpoint (see
  below).

## Known Weaknesses & Version-Specific Issues

### CVE-2025-29927 — Middleware authorization bypass (`x-middleware-subrequest`, CVSS 9.1)
If authorization (or CSP, or a rewrite) is enforced **in middleware**, affected releases
(**11.1.4–15.2.2**; fixed **15.2.3 / 14.2.25 / 13.5.9 / 12.3.5**) can be bypassed by injecting the
`x-middleware-subrequest` header — the framework thinks it's an internal subrequest, skips the
middleware, and returns the protected page. Baseline is usually a `307` redirect to a login route
(e.g. `/api/auth/signin`); the bypass flips it to `200`:
```
curl -i "http://target/dashboard/admin" \
  -H "x-middleware-subrequest: middleware:middleware:middleware:middleware:middleware"
```
The header **value is version-dependent** — try in order (full list in
`payloads/middleware_bypass_cve-2025-29927.txt`): pre-12.2 legacy convention uses the middleware file
path (`pages/_middleware`, nested `pages/dashboard/_middleware` matching route depth); 12.2–15.2.2 use
`middleware` / `src/middleware`; **15.x** needs it repeated **5×** (`middleware:middleware:…`) to
exceed `MAX_RECURSION_DEPTH`. Authenticated pages pull many subresources, so add the header to
**every** request (Match/Replace with an empty match) to keep assets from redirecting.

Same bypass, two other impacts: **CSP bypass** — if middleware sets `Content-Security-Policy`, the
skip drops it (confirm the header is *missing* on the bypassed response → re-enables CSP-blocked XSS);
**cache-poisoning DoS** — aim it at a middleware-fronted route with **no page** behind it (rewrite-only)
so the bypassed request 404/500s; a CDN-cacheable error then denies the route to everyone (re-request
*without* the header to confirm the cached error). **DoS: authorized + non-critical routes only** —
never poison a live production root. False positives: no middleware, Vercel/Netlify edge (opt-in fix
applied), or already patched — pin the version from `__NEXT_DATA__` first.

### CVE-2025-55182 — RSC Flight deserialization → RCE (critical)
App Router deployments exposing Server Actions on **`react-server-dom-webpack` 19.0.0–19.2.0**
(Next.js **15.x / 16.x**) have a server-side prototype pollution during Flight chunk
deserialization that pivots to arbitrary JS → OS command execution in the Node process. Attack chain
(from source): set `"then":"$1:__proto__:then"` to write onto `Object.prototype`; rebind
`_formData.get` to `"$1:constructor:constructor"` so it resolves to the `Function` constructor; place
JS in `_response._prefix` so `Function(_prefix)(...)` executes it. Payload skeleton in
`payloads/flight_rce_cve-2025-55182.json`.
- **Version coverage**: `react-server-dom-{webpack,parcel,turbopack}` vulnerable in 19.0.0,
  19.1.0–19.1.1, 19.2.0; patched in 19.0.1 / 19.1.2 / 19.2.1. Next.js stable 15.0.0–16.0.6 embed the
  vulnerable stack; patch trains 15.0.5 / 15.1.9 / 15.2.6 / 15.3.6 / 15.4.8 / 15.5.7 / 16.0.7 are
  fixed. Canary 14.3.0-canary.77+ also ships the buggy runtime.
- **Also affects** other RSC bundlers (Vite RSC, Parcel RSC, React Router RSC, RedwoodSDK, Waku)
  until they embed patched React.
- **Remote oracle** (Assetnote `react2shell-scanner`): `--safe-check` malforms the Flight message so
  patched servers return `200/400` while vulnerable ones emit **HTTP 500 containing `E{"digest`** in
  the body. That `(500 + digest)` pair is the most reliable published detection. See Testing.

### CVE-2025-55184 / 67779 / 55183 — RSC DoS & source disclosure
Malformed Flight payloads can spin the RSC resolver into an **infinite loop (pre-auth DoS)** or force
**serialization of compiled Server Function source** for other actions. App Router **≥ 13.3**
affected until patched (15.0.x–16.0.x need the specific upstream patch lines). Behind a CDN the hung
connection is held open by cache timeouts, making the DoS cheap. Same triage tell: unpatched → `500`
with `E{"digest`; patched → `400/200`.

### CVE-2025-49005 — RSC cache poisoning (App Router 15.3.0–15.3.2)
Missing `Vary` lets an `Accept: text/x-component` response get cached and served to browsers
expecting HTML — one priming request replaces the page with raw RSC payload. PoC in Testing.

### Header reflection + RSC content-type confusion → stored / 0-click SXSS
Some App Router deployments mirror request headers into the response (via `middleware.ts` /
`proxy.ts`). Send `Rsc: 1` to force a dynamic route to return the RSC payload (dynamic routes reflect
query params in the Flight body after `__PAGE__`; prerendered ones expose `x-nextjs-prerender` and are
less useful). If reflected headers let you pre-seed `Content-Type: text/html`, Next.js keeps the
attacker value (it only defaults to `text/x-component` when no Content-Type is set) → browser parses
RSC as HTML. If a CDN caches it, reflected XSS becomes **stored** XSS (query params usually stay in
the cache key). Amplify from "victim must open payload URL" by poisoning a high-traffic page (e.g.
`/`) with a reflected `Refresh: 0; https://target/path?<same-payload>` header. Triage in Testing.

### SSRF surfaces
- **Image component `/_next/image?url=` (config-driven)** — if `next.config.js` sets
  `images.remotePatterns` `hostname: '**'` (or legacy `images.domains: ['*']`), the server fetches
  arbitrary hosts → blind SSRF. Even without a wildcard, probe whitelisted hosts/CDNs: the Image
  component **follows redirects by default**, so an open-redirect on an allowed host reaches any host.
- **Middleware SSRF — CVE-2025-57822** — passing an unsanitized request object (including headers) to
  `next()` makes it evaluate headers before responding, including honoring an attacker `Location`
  header → the server fetches the attacker's resource. ~5,000+ affected hosts identified in the wild;
  worth a specific check on any Next.js middleware.
- **Server Actions SSRF — CVE-2024-34351** — Next.js **≤ 14.1.1, self-hosted**, using Server Actions
  that **redirect to a relative path**. The handler sends a `HEAD` to the `Host` header's host,
  validates content-type, then `GET`s. Exploit with an OAST server that returns the right
  content-type then `302`-redirects to the target (e.g. cloud metadata) — see Testing.

### Config misconfigurations (`next.config.js`) & client-side bugs
- **CORS** `Access-Control-Allow-Origin: '*'` (in route handlers or middleware) with wide methods.
- **Env exposure** — any var prefixed `NEXT_PUBLIC_` is shipped to the client; a mistakenly-prefixed
  secret (`NEXT_PUBLIC_SECRET_API_KEY`) is retrievable from client JS / network.
- **Open redirect** — dynamic `redirects()` `destination` built from `req.query.url`.
- **Image `domains`/`remotePatterns` too broad** — also enables malicious-image injection/phishing.
- **Webpack alias** exposing a sensitive dir to the client bundle → source/secret leak via source
  maps.
- **Client-side**: `dangerouslySetInnerHTML` with untrusted input (XSS); client-side template
  injection (e.g. `ejs.render` on user input); **Client-Side Path Traversal (CSPT)** — user-controlled
  path segment in a client `fetch()` (e.g. `/api/files/${filePath}`) reroutes legitimate API calls
  (CSRF-style) to `../` targets.
- **Server code leaking to client** — files without `import "server-only"` at the top can end up in
  the client bundle.

### Server artifacts to target via any LFI / download / path-traversal endpoint
If you find a traversal or download API, pull compiled artifacts that leak secrets and auth logic:
- `.env` / `.env.local` — session secrets, provider credentials.
- `.next/routes-manifest.json`, `.next/build-manifest.json` — complete route list.
- `.next/server/pages/api/auth/[...nextauth].js` — compiled NextAuth config (often has **fallback
  passwords** when `process.env` values are unset).
- `next.config.js` / `next.config.mjs` — rewrites, redirects, middleware routing.
(Curated in `wordlists/server_artifacts.txt`.)

## Testing Techniques

Order: **fingerprint+version → enumerate (routes, Server Actions) → test the version-matched CVEs and
config bugs → confirm with proof**.

**1. Enumerate routes via `_buildManifest`** (static export):
```bash
build=$(curl -s http://target/ | grep -oE '"buildId":"[^"]+"' | cut -d: -f2 | tr -d '"')
curl -s "http://target/_next/static/${build}/_buildManifest.js" \
  | grep -oE '"(/[a-zA-Z0-9_\[\]\-/]+)"' | tr -d '"'
```
Drive auth/endpoint testing from the discovered paths (`/docs`, `/signin`, …). See
`scripts/enum_routes.sh`.

**2. Enumerate Server Actions (hash → function name).** In production, actions are opaque hashes in
`Next-Action`. If `productionBrowserSourceMaps` is enabled, minified chunks contain
`createServerReference(...)` calls that (with source maps) map hash → original function name. Grep
downloaded JS with the patterns in `payloads/server_action_hash_extract.txt`, build a hash↔name
dictionary, then **swap the `Next-Action` value** on a valid template POST to reach other actions and
test their authz/input-validation/business-logic. (Burp: `NextjsServerActionAnalyzer`; for us this is
`Bash` + regex + the replay tooling in `../../methodology/agent_tooling.md`.) Note: name disclosure
alone is **not** a finding — it only guides discovery.

**3. Middleware auth bypass (CVE-2025-29927)** — version-gated; send the `x-middleware-subrequest`
header (above / `payloads/middleware_bypass_cve-2025-29927.txt`) at a route that normally `307`s to
login; a `200` with protected content = bypass.

**4. SSRF checks** (use an OAST oracle — `interactsh`, see agent_tooling Collaborator section):
- `/_next/image?url=` → point at your OAST and at internal/metadata URLs; test redirect-following via
  an allowed host.
- Middleware `Location` header (CVE-2025-57822) → send an arbitrary `Location` and watch OAST.
- Server Actions (CVE-2024-34351) → OAST server that answers the `HEAD` with a valid content-type,
  then `302` to the target (cloud metadata). Two-sequence flow described in source.

**5. RSC Flight RCE detection (CVE-2025-55182)** — prefer the **safe oracle** first, don't fire raw
RCE at a live target beyond proof:
```bash
python3 scanner.py -u https://target.tld --path /app/api/submit --safe-check   # react2shell-scanner
```
Vulnerable → `HTTP 500` body containing `E{"digest`; patched → `200/400`. Only escalate to the
`payloads/flight_rce_cve-2025-55182.json` skeleton (e.g. `exec('id')`) to the extent scope allows, and
stop at command-execution proof.

**6. RSC cache poisoning (CVE-2025-49005) triage:**
```bash
curl -k -H "Accept: text/x-component" "https://target/app/dashboard" > /dev/null  # prime CDN
curl -k "https://target/app/dashboard" | head                                     # victim view
```
If the second (no `Accept`) returns JSON Flight instead of HTML → poisonable. **Purge cache after
testing.**

**7. Header-reflection SXSS triage:**
```bash
# Stage 1: force a dynamic route to render as HTML instead of text/x-component
curl -isk -H 'Rsc: 1' -H 'Content-Type: text/html' \
  'https://target.tld/account?pwn=%3Cimg%20src=x%20onerror=alert(1)%3E'
# Stage 2: poison / with a cached browser-side redirect to the same cache key
curl -isk -H 'Refresh: 0; https://target.tld/account?pwn=%3Cimg%20src=x%20onerror=alert(1)%3E' \
  'https://target.tld/'
```
Compare the route with/without `Rsc: 1`; watch `Content-Type`, `Vary: Rsc`, `CF-Cache-Status` /
`X-Cache`, and unescaped query reflection after `__PAGE__`. If `x-nextjs-prerender` is present, move to
a dynamic path. Header-forwarding logic usually excludes `_next/static`, `_next/image`, `favicon.ico`.

**8. Config / client bugs** — inspect JS bundles for `NEXT_PUBLIC_`-leaked secrets and
`dangerouslySetInnerHTML`/template-render sinks; test `redirects()` open-redirect and CSPT `../` in
client `fetch()` path segments.

## False Positives

- **Server-Action / route / function-name disclosure is not itself a vulnerability** — it guides
  discovery; each action still needs a real authz/logic/SSRF finding to report.
- **Version banners can lie / be stripped** — corroborate the version with multiple signals before
  claiming a version-gated CVE; a header alone isn't proof the vulnerable code path is present.
- **RSC oracle nuance** — only `(500 + E{"digest")` is a reliable tell; a bare 500 or a 400/200 is
  not. Prerendered routes (`x-nextjs-prerender`) are poor targets for the reflection/RSC primitives.
- **Image SSRF** — a blocked/allow-listed fetch that only reaches allowed CDNs isn't SSRF unless you
  can chain a redirect; a 400 on `url=` may just be pattern enforcement working.
- **CDN/WAF pages** mimicking framework responses can look like Next.js — confirm from `/_next/`
  assets, not a single header.

## Impact & Reporting Notes

Impact spans the whole range depending on which issue lands: information disclosure (route/Server-
Action/source enumeration, env leaks), **SSRF** → internal services / cloud metadata / RCE chains,
**pre-auth RCE** (Flight deserialization), **pre-auth DoS**, and **cache-poisoning stored/0-click
XSS**. Reporting essentials:
- **Pin the exact version** and show it's within the affected range — non-negotiable for any
  version-gated CVE claim.
- Provide the concrete request/response proof (the `200` bypass, the OAST hit, the `500 + E{"digest`,
  the poisoned-then-victim response pair). For destructive classes stop at minimal proof and **purge
  any poisoned cache**.
- Cross-reference the matching generic class in this project: SSRF →
  `../../vulnerabilities/ssrf/`, prototype-pollution/RCE → the deserialization/prototype-pollution
  classes, the SXSS → `../../vulnerabilities/` XSS, open-redirect → open_redirect. This technology
  file is the *entry point*; the generic class files carry validation/reporting standards.

## References (from source)

[1] Pentesting Next.js Server Actions — Burp extension for hash→function mapping ·
[2] NextjsServerActionAnalyzer — https://github.com/Adversis/NextjsServerActionAnalyzer ·
[3] CVE-2025-55182 RSC RCE exploit tool · [4] CVE-2025-55182 & CVE-2025-66478 "React2Shell" ·
[5] 0xdf — HTB "Previous" (middleware bypass, static-export recon, NextAuth leak) ·
[6] assetnote/react2shell-scanner · [7] Next.js Security Update 2025-12-11 (CVE-2025-55183/55184/67779) ·
[8] GHSA-r2fc-ccr8-96c4 / CVE-2025-49005 cache poisoning · [9] Re:CACHE — 0-Click SXSS on Next.js ·
[10] MDN Refresh header · [11] Next.js proxy matcher docs · HackTricks Next.js · Intigriti SSRF guide.

---

Supporting files alongside this README:
- `wordlists/server_artifacts.txt` — compiled artifacts / secret files to target via LFI/download
- `wordlists/next_fingerprints.txt` — `/_next/*` paths, headers, and markers to confirm Next.js
- `payloads/flight_rce_cve-2025-55182.json` — RSC Flight prototype-pollution→RCE skeleton (authorized use)
- `payloads/middleware_bypass_cve-2025-29927.txt` — the `x-middleware-subrequest` bypass header
- `payloads/server_action_hash_extract.txt` — `createServerReference` regexes (hash↔function name)
- `scripts/enum_routes.sh` — buildId + `_buildManifest.js` route enumeration

`technology-agent` reads this file first, then uses these directly via `Bash`.
