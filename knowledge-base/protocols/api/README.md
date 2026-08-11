---
name: api_testing
description: Web API (REST/JSON, SOAP/XML, tRPC) pentesting methodology — recon, endpoint/parameter discovery, method/content-type tampering, mass assignment, server-side parameter pollution, AuthN≠AuthZ (BFLA/BOLA), SOAP XXE / Apache CXF XOP SSRF, and token attacks. Read by recon-agent (API recon) and the API-facing testers (idor/bfla/mass-assignment/business-logic). GraphQL has its own file at ../graphql/.
---

# Web API Pentesting

Organized from a provided source (George's notes + HackTricks "Web API Pentesting" / "API Recon").
Every application worth testing has an API behind it (see `CLAUDE.md` → baseline specialists), so
this is a shared methodology the API-facing testers and recon lean on. GraphQL is separate —
`../graphql/`.

## Know the endpoint first

For each endpoint (e.g. `GET /api/books`, `/api/books/mystery`) establish before testing:
- The **data it handles** — **mandatory** vs **optional** parameters.
- The **request types** it accepts — supported **HTTP methods** and **media formats** (Content-Types).
- Its **rate limits** and **authentication** mechanism.

## API Recon (discovery)

**Directory / path indicators** — `/api`, `/api/v1`, `/v1`–`/v3`, `/rest`, `/swagger`,
`/swagger.json`, `/openapi.json`, `/api-docs`, `/doc(s)`, `/graphql`, `/graphiql`, `/altair`,
`/playground`. **Subdomains** — `api.`, `uat.`, `dev.`, `developer.`, `test.`. Watch responses for
tells like `{"message":"Missing Authorization token"}`. (Curated in `wordlists/api_indicators.txt`.)

**Reach the base docs** — strip the resource and hit `/api` or `/api/v1` directly; it often
redirects to Swagger / API docs. If you find `swagger`/`openapi.json`/`api-docs`, **read it fully** —
it usually lists parameters the frontend never uses.

**Passive sources (safe, local — they query third parties, not the target):**
- **Shodan** (CLI is installed & keyed on this machine): find API hosts by domain + JSON content-type.
  ```bash
  shodan search 'hostname:"target.com" "content-type: application/json"' --fields ip_str,port,hostnames
  ```
- **Google/Git dorking** — `inurl:"/wp-json/wp/v2/users"`, `intitle:"index.of" intext:"api.txt"`;
  GitDork for `swagger.json`; run `trufflehog` for secrets in repos.
- **Wayback Machine** — historical API docs surface **Zombie/forgotten APIs** (Improper Assets
  Management, old versions).
- **Third-party dirs** — GitHub, Postman Explore, APIs Guru, ProgrammableWeb, RapidAPI, Public-APIs.
- **JavaScript** — the richest source of hidden endpoints and parameter names. Grep bundles for
  `fetch(`, `axios(`, `XMLHttpRequest`, and param-ish tokens (`reset_token`, `email`, `field`,
  `username`, `role`, `admin`, `include`). See the JS-analysis section of
  `../../reconnaissance/attack_surface_mapping.md`.

## Core testing techniques

- **HTTP method tampering** — vary `GET/POST/PUT/DELETE/PATCH` on the same endpoint; unexpected
  methods leak data or actions. **Read the error messages** — they often tell you which methods/params
  are allowed; try the allowed one, and if *that* also errors, learn *why* from the message.
- **Content-Type / media-type manipulation** — switch `application/json` ↔ `application/xml` ↔
  `x-www-form-urlencoded`; parser differences expose bugs (and XML opens XXE). Error messages reveal
  the right request shape.
- **Endpoint/path fuzzing** — take a known route, drop the verb segment, and fuzz with a wordlist
  (e.g. `GET /api/users/update` → fuzz where `update` was). Heavy fuzzing runs on the **VPS** (see
  `../../methodology/agent_tooling.md`).
- **Parameter discovery** — from JS and docs above, plus `arjun` for hidden params.
- **Mass Assignment** — send a benign write (`PATCH /api/users/`) and separately read the object
  (`GET /api/users/123`) to learn its fields (e.g. `"isAdmin": false`). Then re-send the write
  **adding fields that weren't in the original request** (`"isAdmin": true`, `"role":"admin"`) and see
  if they stick. Full class: `../../vulnerabilities/mass_assignment/`.
- **Server-side Parameter Pollution (HPP)** — on endpoints that use your input for a lookup
  (`/api/search?q=`, `/api/user?username=`, `POST /forgot-password`, `POST /invite`): first
  **calibrate** — send a *valid* value (`username=administrator` → real data), then a *broken* one
  (`administratorx` → e.g. `Invalid username`), so you know the server processes the value. Then
  inject a **new parameter** with a URL-encoded separator (`#`, `&`, `?`, `=`), e.g.
  `administrator%26x=y`, and watch for a changed response / `Unknown parameter` / `Parameter not
  supported` — a differing response strongly suggests it's vulnerable. Exploit by fuzzing the
  injected param name from a wordlist. **Full technique (client HPP, per-technology parsing, SSPP,
  JSON injection) in `../../methodology/parameter_pollution.md`.**
- **Response-diff discipline** — don't only look for `200`. Compare **body size**, **JSON shape**,
  **error messages**, **response time**, and **headers**. A `Response Length +15 bytes` can be the
  only tell — and it's enough.
- **Version testing** — older API versions (`/v1` vs `/v2`) are often weaker; test each. Also try
  unexpected data types in JSON and wildcard characters.

## Authorization — AuthN ≠ AuthZ (BFLA / BOLA)

A valid session is *authentication*; it does **not** imply the caller has the *role* for an action.
This is the #1 API bug. Test sensitive procedures from a **low-privilege** account.

**tRPC/Zod pitfall (CVE-2025-59305 pattern)** — `protectedProcedure` checks the session but not the
role, so any authenticated user may hit admin-grade procedures. Black-box signal:
`POST /api/trpc/<router>.<procedure>` succeeding for a basic account (JSON body wrapped as
`{"input":{...}}`); self-serve signup makes this trivially exploitable. Enumerate via
`list`/`all`/`status` procedures, then invoke privileged ones (e.g. `.retry`). Curls in
`payloads/trpc_bfla.md`. Impact: data corruption via non-idempotent restarts, DoS via worker/DB
starvation. This is exactly what `bfla-agent` / `idor-agent` cover — the baseline API dispatch.

## SOAP / XML APIs

- Documentation via **WSDL** at `?wsdl`; generate valid requests (SoapUI, Burp WSDLer, a traced
  client, or decompiled stubs) before attacking.
- **XXE** — DTDs are often restricted, but **CDATA** can carry a payload if the XML stays valid.
- **Apache CXF MTOM/XOP file-read / SSRF (CVE-2022-46364)** — if a SOAP param accepts an inline
  `xop:Include` inside a `multipart/related` request whose root part is `application/xop+xml`, CXF
  parses the `href` and fetches it. `file:///etc/passwd` → local file read if reflected; `http://`
  → blind SSRF to internal services otherwise. Body template in `payloads/cxf_xop_ssrf.xml`.
  High-value reads after LFI: `/etc/systemd/system/*` & `/lib/systemd/system/*` (`ExecStart=`,
  `EnvironmentFile=`, creds on the command line), `/proc/<pid>/cmdline`, `/proc/<pid>/environ`.
  Cross-ref SSRF class `../../vulnerabilities/ssrf/`.

## Token attacks

If the API issues session/auth tokens, sample many and check for predictability/low entropy
(Sequencer-equivalent) — collect 20+ tokens and analyze with the entropy script in
`../../methodology/agent_tooling.md` (Sequencer section). Sequential/timestamped tokens are
forgeable even when they look complex.

## Tools (agent-executable — no Burp)

- **`kiterunner`** — API endpoint/route discovery & brute (uses API-route wordlists, not plain dirs):
  `kr scan https://host/api/ -w routes-large.kite -x 20` · `kr brute https://host/api/ -A raft-large-words -x 20`.
- **`sj`** (BishopFox) — audits exposed Swagger/OpenAPI files for weak auth on their endpoints.
- **`arjun`** — hidden parameter mining. **`ffuf`** — path/param fuzzing.
- Others noted in source: `automatic-api-attack-tool`, `Astra`, `restler-fuzzer`, `Cherrybomb`, plus
  the **OWASP API Security Top 10** as the class map.
- **Anything wordlist-driven / high-volume (kiterunner, ffuf, restler) runs on the VPS**, not the
  local link — see the VPS rule in `../../methodology/agent_tooling.md`. Passive recon (shodan,
  wayback, dorks) is fine locally.

## Reporting notes

Score on demonstrated impact and file under the concrete class: mass assignment →
`../../vulnerabilities/mass_assignment/`, BFLA/BOLA → `../../vulnerabilities/bfla/` &
`../../vulnerabilities/idor/`, SSRF (CXF) → `../../vulnerabilities/ssrf/`, HPP as its own finding.
This file is the API-specific *entry point*; the class files carry the validation/reporting bar.

---

Supporting files alongside this README:
- `wordlists/api_indicators.txt` — API path/subdomain indicators + response tells
- `wordlists/param_names.txt` — parameter names to hunt/fuzz (from JS/docs/source)
- `payloads/cxf_xop_ssrf.xml` — Apache CXF MTOM/XOP SSRF/file-read body (CVE-2022-46364)
- `payloads/trpc_bfla.md` — tRPC `protectedProcedure` BFLA enumeration/exploit curls
