---
name: xss
description: Cross-Site Scripting (reflected, stored, DOM-based) + JS code injection — a data-flow-first methodology: understand the DOM, find where input enters (source) and where it lands (context/sink), map the 7 compensating controls, break out of the context, and weaponize into real impact. Organized from a researcher's full methodology transcript (arson/arsinsecurity, Part 1: unauthenticated reflected).
---

# Cross-Site Scripting (XSS) / Client-Side Injection

## Core mental model

XSS — and every client-side injection (DOM XSS, prototype pollution, client-side template injection)
— is fundamentally **injecting malicious data into the DOM (Document Object Model)**. You are not
attacking the server; **the exploit runs in the victim's browser sandbox**, so a finding only matters
if you can **deliver the payload to a victim** (almost always via a URL). "HTML is the nouns, CSS the
adjectives, JavaScript the verbs." The DOM changes two ways: (1) a **server round-trip** reflects your
input into the response, which is written into the DOM; (2) **client-side JS** takes input and
manipulates the DOM with no request at all (DOM-based).

You cannot hunt XSS well without reading and understanding client-side JavaScript. Recommended:
*"JavaScript for Hackers."*

## The two questions that decide everything

For every reflected/controllable value, ask:
1. **Where does the payload come from** in the request → **deliverability**:
   - **URL / GET parameter = ideal** — send a link, fires with no user interaction.
   - **POST body the victim must submit = self-XSS** — not weaponizable (common invalid report).
   - **Cookie / header (User-Agent, Referer) = bad delivery** — you can't set a victim's cookie via a
     link; needs a **watering-hole** or a **cache-poisoning** angle. Great DOM position, hard delivery.
2. **Where is it reflected** in the response → **context** (see Contexts below):
   open DOM (best) > inside `<script>`/JS > attribute (worst).

Deliverability + context together tell you if it's worth the effort **before** you fight the filters.

## What real hunting looks like

- Public unauthenticated pages are **fuzzed to death** by scanners — the obvious login page won't have
  a bare `<script>` reflection. Real bugs live in **hidden subdomains, hidden endpoints, and custom
  JS**, gated behind **layers of compensating controls (defense in depth)**.
- The classic beginner trap: input reflects, `<` `>` look unsanitized, but nothing fires — **because
  of the compensating controls below**, not because you're one payload away.
- **There are no secret payloads and no shortcuts** for client-side injection (unlike IDOR/SSRF).
  You characterize the target's tech stack and controls by hours of testing. Pull payloads from public
  cheat sheets; understanding the *categories* of bypass beats hoarding wordlists.

### Three strategies (this source = Strategy 1)
1. **Unauthenticated / wide scope** — hidden subdomains & apps, server-reflected input → DOM. Highest
   impact (any visitor is a victim). Mostly **recon + enumeration**, less filter-fighting.
2. **Authenticated routes** — register accounts, hunt **hidden endpoints/functionality**; more
   reflections, more controls.
3. **DOM-based / custom JS** — inject a source → sink in **custom** JS (not React/Angular/3rd-party —
   that's CVE research). No server request, so the **WAF is irrelevant** here.

## The 7 compensating controls (check every vector against these)

Group A — **"is it worth my time?" (weaponization gate):**
1. **Cookie flags** — esp. `HttpOnly` (can JS read the session/auth cookie?) and `Secure`. An auth
   token *without* `HttpOnly` is the jackpot (steal → account takeover).
2. **Browser security headers** — `X-Frame-Options`, `X-Content-Type-Options: nosniff`, HSTS,
   `Cache-Control`, `X-XSS-Protection` (misconfig can *cause* XSS; 0 = off).
3. **Content-Security-Policy** — `script-src`; **`Report-Only` = doesn't block (great for us)**;
   `unsafe-inline`/`unsafe-eval` = ideal; allowed external hosts (a dangling CNAME / takeover on a
   CSP-allowed host lets you host your payload within CSP). Paste it into **Google CSP Evaluator**.

Group B — **"can I get JS to execute?" (exploitation gate):**
4. **WAF** — see Filter/WAF bypass.
5. **Client-side validation** — never stops you (bypass with `curl`/proxy) but **tells you what the
   devs feared** → check if the server replicates it (often a different team → gaps).
6. **Server-side validation** — *strips/removes* characters. Granular per-character behavior is the
   tell (and the crack). Note it may target SQLi/command-injection, not just XSS.
7. **Output encoding** — *transforms* characters (URL/double-URL/base64/unicode). **Different
   methodology from validation:** you don't "break" it, you find an input the encoder mishandles so a
   raw char (esp. `"`) survives.

Distinguish validation vs encoding **by fuzzing**: removed = validation; consistently transformed =
encoding.

## Types

- **Reflected** (Strategies 1–2) — request → reflected in response → DOM. Deliver via URL.
- **Stored** — input saved and later rendered on another page (watch values appended into cookies /
  stored blobs with delimiters). Higher impact, no per-victim delivery.
- **DOM-based** (Strategy 3) — client-side JS: **source → sink**, no server request. Read custom JS.
- **Self-XSS** — POST-body/user-submitted → invalid.
- **JavaScript code injection** — input reflected *inside* application JS: you inject **code** (close
  the statement, append JS), not an element — target `eval`. High value when the source is controllable.
- Siblings: **client-side prototype pollution** (needs the actual vulnerable deep-merge method — a
  CVE-scanner version hit is *not* a bug), **client-side template injection**.
- **Blind XSS** — not covered by this source; pair a stored injection with an OOB/callback collector
  (see `../../methodology/agent_tooling.md` Collaborator→interactsh; a hosted blind-XSS collector).

## Third-party code — how to treat it (mind this, per the video)

XSS in **third-party code is a different game from app-misconfig hunting** — handle it deliberately
so you don't burn time where it's already been researched to death:

- **Libraries / frameworks (React, Angular, Vue, jQuery, lodash)** — finding XSS *inside* them is
  **CVE / security research**, the hardest path; beginners waste hours in React/Angular internals.
  **Don't hunt XSS in the framework** — hunt it in the app's **custom** JS and in how the app *uses*
  those libraries.
- **A CVE-scanner "vulnerable version" alert is not a bug.** The app must actually call the
  **vulnerable method** (e.g. lodash prototype pollution needs an unsafe deep/recursive merge).
  Confirm by **fuzzing**, never by the version string — "if your fuzzers aren't finding it, there's
  probably nothing there." Route a real third-party-CVE candidate to **`dependency-agent`** (SCA);
  don't do that CVE research inside the XSS pass.
- **Vendor-hosted pages** — Microsoft/Azure/Cisco login pages, and **pre-built** vendor error pages
  (CloudFront / .NET / framework 404s) that reflect your input: bypassing those = **vendor CVE
  research**, heavily tested, low ROI. Distinguish **custom vs pre-built first** ("show response in
  browser" / fingerprint the page) and spend your time on the **custom** ones.
- **The one third-party angle that IS for us:** a **CSP-allowed external host**. If `script-src`
  trusts a third-party host that has a **dangling CNAME / is takeoverable**, you can host your payload
  there and execute *within* the CSP — a real, high-value path (a subdomain takeover in its own right).

Bottom line: **your bugs are in the custom code; third-party is CVE research** — note it, route it to
`dependency-agent`, and move on, unless it's the CSP-allowed-host takeover angle.

## Sources & sinks

**Sources** (input entry): path, GET/POST params, **cookies**, headers (**User-Agent**, Referer);
client-side `window.location.search`, `window.location.hash`, `document.location`. Concrete param
names seen: `returnUrl`, `redirect_uri`, `callback`, `keyword`/search, `path`, `code_challenge`.
**Sinks** (execute JS / write DOM): `eval`, `innerHTML`-style DOM writes, setting an anchor `href` /
form `action` / hidden inputs, `document.write`, and anything passing input into a JS method. A sink =
"a method that executes JavaScript or writes to / manipulates the DOM." (Full list in
`wordlists/sources_and_sinks.txt`.)

## Hunting workflow

1. **Recon → triage subdomains/hosts** into: no-functionality, restricted (403/401 → try bypass),
   API (404 at root → fuzz endpoints/params; watch JSON served as `text/html`), external-service
   logins (CVE-only), internal services (session-sharing = high value), full auth app. "Get dug in
   like a tick" on the no-functionality/hidden endpoints others skip — force *any* different response
   (fuzz endpoints/params/headers/cookies, change method GET→POST/PUT, change Content-Type to JSON).
2. **Find reflections across the whole target — then test by hand.** The researcher used Burp's
   scanner *only* as a reflection finder (all issue checks off except "input reflected/stored" +
   "suspicious transformation"), and did every bit of the actual XSS work manually. Reproduce that:
   automate only the **reflection detection** — collect every param-bearing URL (`endpoints.md` +
   `gau`/`waybackurls`/`katana`) → `uro | gf xss` → **`Gxss`/`kxss`** (which params reflect a
   marker, and **which special chars survive unencoded** — the automated canary/`arson` scan). Add
   `arjun` for hidden params. Then **do the rest by hand** (steps 3–4 below). **Don't** substitute a
   full auto XSS scanner (`dalfox`) for the manual work — public surface is already fuzzed to death by
   those; a `dalfox` hit is at most an unverified lead. Pipeline + rationale in
   `../../methodology/agent_tooling.md`. Runs on the **VPS**, low-and-slow. (Caido variant: history →
   `caido_batch_send` a canary → `caido_diff_responses`.)
3. **Read each reflection's context and Content-Type.** Reflection in `application/json` isn't XSS
   *unless* served as `text/html` (a real, common misconfig). Reflection in a `.js` file or a cookie
   with no rendered DOM → JS-injection maybe, no element to write. Distinguish a **custom** 404/page
   from a **pre-built** (CloudFront/.NET) one — bypassing the latter = vendor CVE research, low ROI
   ("show response in browser" to tell).
4. **Characterize the WAF** (below), **break out of the context** (below), then **escalate to real
   impact** (below).
5. **DOM-based**: on pages loading large **custom** JS that reshuffle the DOM from input (e.g. a
   `keyword` search with no server request), read the JS for source→sink; confirm in a real browser
   via the `agent-browser` skill (DOM-Invader-style).

## Contexts & breaking out

Where the payload lands is the single biggest factor:
- **Open DOM (HTML body)** — *best* (~8/10). Input isn't inside an element or attribute; create a
  fresh element and execute freely.
- **Inside `<script>` / JS context** — very favorable; you're writing JS directly (e.g. reflected into
  a config value / JSON). Break out of the surrounding quotes, then execute.
- **HTML attribute context** — *worst*. The **only** way out is getting a **raw `"` (double quote)**
  to render — there is no HTML alternative. If the encoder returns `%22`, that's not "safe", but the
  double quote is your sole lever; find an encoding it mishandles.
- **URL context** (reflection into a URL inside an attribute) — with URL-encoding, surprisingly hard
  to break out of.
- **JS code-injection context** (reflected into an application JS response) — inject **code** around
  `eval`: cleanly close the existing statement, append your JS. High value (8/10) when controllable.

Determine context by sending the canary, finding every reflection, and reading exactly what surrounds
it + the Content-Type.

## Filter / WAF bypass

**Characterize first — don't spray.** Send individual characters/tokens and keep two columns: **catch**
(blocked) and **bypass** (what gets through). Techniques (in `payloads/waf_probes.txt`):
- **Baseline loud probe** `<script>alert(1)</script>` — confirm the WAF reacts at all.
- **Case variation** `<sCrIpT>` (often fails, always try).
- **Duplicated char** `<<script` — defeats a single `.replace()` (vs `.replaceAll()`), more for
  server-side validation.
- **Extra/injected bracket** to break the WAF regex (worked in the source).
- **CR/LF injection** `%0D` / `%0A` to split a blocked keyword.
- **String concatenation / `+`** to reassemble a blocked keyword.
- **Backticks** `alert\`x\`` instead of `()`.
- **Element switch** — if `<script>`/`<svg>` are blocked but `<img>`/`<a>` aren't, pivot to the allowed
  element and pull element-specific payloads from PortSwigger's cheat sheet.
- **`javascript:` scheme / data URLs** — often unfiltered (a big topic in its own right).
- **URI-scheme carrier + entity-colon + `/**/`** — `<object/data="javascript&colon;alert/**/(document.domain)">`:
  the rarely-blocked `<object>`/`<embed>` tag carries the scheme, `&colon;` hides the `:`, and `/**/`
  splits the keyword past the regex (bypassed CloudFront WAF — N45HT). See `waf_probes.txt`.
- **Break the encoder** — fuzz URI-hex, double-URI-hex, unicode, double-encoding, special chars, and
  **null byte** to make the sanitizer emit the raw character (esp. a raw `"` in attribute context).
- **Identify the WAF product** (CloudFront vs AWS WAF, etc.) and look up its known behavior.

Reality: a WAF is *one* control, always a cat-and-mouse game, and does **nothing** for DOM-based
(Strategy 3). Resources: **OWASP XSS Filter Evasion Cheat Sheet**, **PortSwigger XSS cheat sheet**,
**book.hacktricks.xyz** (also 403/401 bypass), GitHub "awesome-waf".

## Validation — proving real impact (beyond `alert(1)`)

- **Session/auth token theft** → account takeover, gated by cookie flags: if the auth token lacks
  `HttpOnly`, JS can read and exfil it (huge). If `HttpOnly`, get creative.
- **Session-riding** — chain the JS execution with **CSRF** to act as the victim.
- **Web cache poisoning + XSS** — poison a cached response (or a cached JS file via `User-Agent`
  injection) so every visitor is a victim with no per-victim delivery. Judge via `Cache-Control`.
- **CSP as the gate** — `Report-Only`/`unsafe-inline`/`unsafe-eval`/permissive hosts = weaponizable;
  strict CSP = exploitable in theory, hard to weaponize (score lower).
- **Score each vector 1–10** on (bypass all controls **and** weaponize). Use it to decide dig-vs-move.
  Tailor the impact narrative to the program (e.g. customer-data/compliance over fraud).

## False positives & pitfalls

- Reflected + raw `<`/`>` but no execution = compensating controls, not "almost there."
- Getting `%22`/`%3C` back ≠ "not vulnerable" — encoding may be breakable.
- CVE-scanner "vulnerable jQuery/lodash version" ≠ a bug — the app must call the vulnerable method;
  confirm by fuzzing.
- Reflection in JSON is safe *while* the Content-Type holds — verify it isn't served `text/html`.
- Pre-built (CloudFront/vendor) 404/pages = CVE research, low ROI; custom pages are the target.
- 3rd-party library XSS (React/Angular internals) = security research, not app misconfig.
- Self-XSS (POST/user-submitted) = invalid. Restricted-403 and non-public-API reflections = rare.
- Output encoding ≠ server-side validation — different bypass methodology (circumvent vs break).
- HTTP quirk: a GET in Repeater/raw needs the trailing blank line (two CRLFs) or the server hangs.

## Tools (agent-executable — no Burp GUI)

- **Reflection/param discovery**: canary injection + Caido MCP (`caido_*`) where wired; **`arjun`**
  (hidden params/headers — Param-Miner equivalent); ffuf for endpoint/param fuzzing. See
  `../../methodology/agent_tooling.md`. Heavy fuzzing → **VPS**, low-and-slow.
- **DOM confirmation**: the `agent-browser` skill (real DOM/JS/session; DOM-Invader-style source→sink).
- **403/401 bypass**: HackTricks techniques (the "403 Bypasser" equivalent).
- **Recon/OSINT**: subdomain enum, `shodan-agent`, `dorks-agent` (Swagger/OpenAPI, tech-stack, CVEs).
- **CSP**: Google CSP Evaluator. **Cheat sheets**: OWASP filter-evasion, PortSwigger XSS, HackTricks.
- **Wordlists (SecLists)**: `raft-*` directories, `api/api-*` endpoints, header-name lists; the
  encoding fuzz sets (uri-hex, double-uri-hex, unicode, double-url, special-chars, null-byte).

## Reporting Notes

State the **source** (and thus deliverability — URL vs self/cookie), the **context** it reflects into,
the exact payload that executes, and the **weaponization** (token theft / cache poisoning / CSRF
chain) with the concrete impact tailored to the program. Note which compensating controls you passed.

---

Supporting files:
- `payloads/waf_probes.txt` — WAF characterization probes + per-context break-out probes
- `payloads/context_breakout.txt` — break-out payloads by context (open DOM / script / attribute / URL / eval)
- `wordlists/sources_and_sinks.txt` — sources (input entry) and sinks (DOM execution) to grep/trace

`xss-agent` reads this file first, then `../../methodology/agent_tooling.md`. Heavy fuzzing runs on the VPS.
