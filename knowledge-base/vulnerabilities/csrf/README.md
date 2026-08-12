---
name: csrf
description: Cross-Site Request Forgery (CWE-352) — force a victim's authenticated browser to issue a state-changing request cross-site using ambient credentials. Covers the "is CSRF even possible?" decision (ambient creds / unpredictable params / simple-vs-CORS request), where to hunt, and the full bypass tree: token flaws (missing/empty/removed, not-session-bound global pool, reuse/weak integrity, double-submit, token-in-cookie + CRLF), method bypass (POST->GET, _method / override headers, HEAD), Referer/Origin bypass, Content-Type/preflight bypass, JSON CSRF, client-side CSRF / CSPT2CSRF, browser-to-localhost, and chains (login-CSRF + stored XSS, stored CSRF, clickjacking). Organized from HackTricks + TrustFoundry flowchart.
---

# Cross-Site Request Forgery (CSRF)

An attacker forces a victim's **authenticated browser** to send a **state-changing** request to the
target, and the browser attaches the victim's **ambient credentials** (session cookie / HTTP Basic)
automatically. The attacker never reads the response — CSRF is about *causing an action*
(change email/password, add payment method, promote role, transfer balance), not stealing data. The
whole game is: is the action forgeable, and does the app's anti-CSRF defense actually hold?

## 1. Is CSRF even possible here? (decide before you build a PoC)

Walk this before spending time — it's the TrustFoundry flowchart distilled. All four must hold:

1. **A valuable state-changing action** — password/email change, role/privilege change, add funds/
   payment, delete/suspend, security-settings/2FA change, logout, add-to-cart, like/comment. (§2.)
2. **Ambient credentials** — the request authenticates via a **cookie or HTTP Basic** that the browser
   sends by itself. If auth is a **bearer token / custom header added by JS only**, classic cross-site
   CSRF **fails** at the door — but check **client-side CSRF / CSPT2CSRF** (§9), where the trusted
   frontend attaches those headers *for you*.
3. **No unpredictable parameter** — a per-request/per-session **CSRF token** (or other unguessable value)
   the attacker can't predict kills it *unless* the token handling is bypassable (§4).
4. **The request is forgeable cross-site** given browser rules:
   - **Simple request** (GET/HEAD/POST with only `application/x-www-form-urlencoded`, `multipart/form-data`,
     or `text/plain`, no custom headers) → forgeable with a plain HTML form / tag. No preflight.
   - Needs **custom headers / other content-types / other methods** → the browser sends a **CORS
     preflight**; forgery only works if the server's CORS response allows it (ACAO reflects the
     attacker origin **and** `Access-Control-Allow-Credentials: true`, or a vulnerable subdomain is in
     the allowlist). Otherwise → **CSRF not possible** by the classic path (revisit §4/§9 for bypasses).

If auth is non-ambient, the token is sound and session-bound, and the request needs a preflight the CORS
policy denies → it's genuinely **CSRF Not Possible**; move on.

## 2. Where to hunt (highest-impact actions)

Change email / password / phone, add/modify payment method, make a transaction / transfer balance,
change a user's **role/permissions** (privilege escalation), enable/disable **2FA** or change security
questions, delete/suspend account, profile/PII changes, subscription changes, logout (forced), add-to-
cart / like / comment / support tickets, and **third-party integration** actions. Also test **login**
(login CSRF → §10) and **password-reset** flows. A CSRF that flips a security setting or role is
high/critical; a like/logout is low.

## 3. Read the defense first

Capture the state-changing request in the proxy. Note **every** anti-CSRF signal: a token in a body
param / header / hidden field, `SameSite` on the session cookie, whether it's a `application/json`
POST, an `Origin`/`Referer` check, a re-auth/captcha gate, a double-submit cookie. Then attack the
specific defense present. Quick trick: in Burp use **Copy as fetch** to see exactly what the browser
would send. When you can't see the response, test **blind CSRF** via a side effect in a second
authenticated session / audit trail / OOB callback.

## 4. Token-validation bypasses

Try in this order (requests + PoC shapes in `payloads/token_bypasses.txt`, PoC gallery in
`payloads/poc_templates.html`):

- **Token not validated when absent** — *remove the whole parameter* (not just blank it). Many apps
  validate only "if token present."
- **Empty value accepted** — send `csrf=`; some checks only assert the param exists.
- **Token not tied to the session (global pool)** — log in as yourself, take **your** valid token, and
  use it in the victim PoC. If accepted for the victim, it's not session-bound → reliable cross-victim
  CSRF (also makes **stored CSRF** work with one static token).
- **Weak integrity / reuse** — if a token is fixed per account (or reusable), grab an old token and
  replay it.
- **Static + dynamic split** — token like `837456mzy29jkd`**`911139`** vs `…`**`337221`**: the prefix is
  static; try sending only the static part (or a constant) — some checks only compare the static half.
- **Predictable / decryptable** — analyze structure (length, encoding, hash). If it's a hash of
  something known (username/email/timestamp), forge it.
- **Method-conditioned** — token only checked on POST (§5).
- **Custom-header token** — if protection is a custom request header carrying the token: (a) drop the
  header + token entirely; (b) send same length, different token. If either is accepted → bypass.
- **Double-submit cookie** — token compared between a cookie and a body param, with no server-side
  binding. If you can **set/predict the cookie** (a CRLF/header-injection or a subdomain cookie-write),
  set both cookie and param to the *same* attacker value: `csrf_token=not_a_real_token` in both →
  accepted. (See the CRLF `Set-Cookie` PoC in `poc_templates.html`.)
- **Token verified only against a cookie you can plant** — chain a **CRLF** on the target to
  `Set-Cookie: csrf=<known>` via an `<img>`, then submit the form with that same known value. Note: if
  the token is bound to the **session** cookie this fails (you'd be attacking yourself).

## 5. HTTP-method bypasses

- **POST → GET (method-conditioned validation)** — apps that `return true` for non-POST verbs and read
  params from `$_REQUEST`: re-issue the same action as **GET** with no token
  (`GET /admin/users/role?username=guest&role=admin`). Frequently pairs with reflected XSS served as
  `text/html`.
- **`_method` / override headers** — a `PUT/DELETE/PATCH` handler reachable via `POST` +
  `_method=DELETE` (body or `?_method=`), or `X-HTTP-Method` / `X-HTTP-Method-Override` /
  `X-Method-Override`. Common in Laravel/Symfony/Express; devs skip CSRF on "impossible-from-browser"
  verbs. Enforce on the **effective** method.
- **HEAD** — some stacks route HEAD through the GET handler (body suppressed). If GET is limited, a
  HEAD may execute the GET code path.

## 6. Referer / Origin-check bypasses

- **Suppress Referer** — `<meta name="referrer" content="never">` (or `no-referrer`) so a
  "validate only if present" check passes.
- **Substring / regex lookalikes** — trusted-string checks fall to `http://mal.net?orig=http://example.com`
  (ends with trusted), `http://example.com.mal.net` (starts with trusted), or `Referer:
  example.com.attacker.com`. To get the trusted domain into the Referer *query*, use
  `content="unsafe-url"` + `history.pushState('', '', '?trusted.example.com')`.
- **Fail-open** — if the app only checks `Origin`/`Referer` **when present**, strip them. Validate:
  when both are absent it should **fail closed**.

## 7. Content-Type / preflight bypasses (for JSON endpoints)

A JSON endpoint that also processes other body formats is CSRF-able without a preflight:
- HTML form with `enctype="text/plain"` (or `x-www-form-urlencoded` / `multipart/form-data`) — the 3
  **simple** content-types that skip preflight.
- **JSON smuggled as `text/plain`** — a form input named `{"phone":"…","a":"` valued `"}` serializes to
  valid JSON body; the server that trusts the parsed body accepts it (PoC in `poc_templates.html`).
- **Content-Type tricks** — try `text/plain; application/json`, `text/xml`, and just sending
  `application/json` anyway (some servers don't require the header). SWF-based sends are a legacy option.

## 8. JSON-based CSRF & domain confusion

Beyond §7, the classic JSON CSRF PoC uses `enctype="text/plain"` + a padded input, and
`history.pushState("", "", "/anything@account.example.com")` to bend a Referer/Origin domain-confusion
check into passing. Full PoC in `poc_templates.html`.

## 9. Client-side CSRF / CSPT2CSRF (modern SPAs)

When the frontend **builds** an authenticated request from user-controlled input (URL params, path
segments, fragment, `postMessage`, `localStorage`, an uploaded JSON/config), and that data reaches a
`fetch()`/XHR **path** sink, the browser emits a **same-origin** request — so `SameSite` cookies send,
the frontend attaches CSRF headers/bearer **for you**, and `Origin`/`Referer` look legitimate. This
turns path/URL manipulation into CSRF even when cross-site form PoCs fail.
- **Hunt**: instrument `fetch`/XHR (`eval-villain`), search for `../`, `%2e%2e/`, encoded slashes,
  attacker-controlled full paths; check whether a controlled **GET** sink can feed a second
  **state-changing** sink (Client-Side Path Traversal → CSRF chain).
- **Upload gadget → CSPT2CSRF** — a file that passes server validation but is valid JSON to the
  frontend: `{"aaa":"WEBP","_id":"../../../../admin/users/promote"}` (magic-byte-only validator) or
  `{"id":"../CSPT_PAYLOAD","%PDF":"1.4"}`. Viewing/importing the file fires the same-origin CSRF.
- Tooling: `CSPTBurpExtension` to correlate client-controlled sources with request-path sinks. More in
  `payloads/json_and_cspt2csrf.txt`. Confirm in a real browser (`agent-browser`/playwright).

## 10. Chains & special cases

- **Login CSRF + stored XSS** — force the victim to log into an **attacker-controlled** account (login
  endpoint with no per-session token/origin check), then auto-navigate to an authenticated page holding
  the attacker's **stored XSS** → token theft / session hijack / escalation. Apply CSRF protection to
  login too.
- **Stored CSRF** — persist a passive `<img src="…/account/settings?newEmail=attacker@…">` via a
  rich-text/HTML-injection surface; every viewer performs it with their cookies (reliable if the token
  is a non-session-bound global one, §4).
- **Clickjacking** — if anti-CSRF is UI-based and the page is framable, a transparent iframe overlay
  can drive the action (framebusting/`X-Frame-Options`/CSP `frame-ancestors` test in
  `poc_templates.html`).
- **Subdomain takeover + CORS** — a taken-over subdomain that's in the CORS allowlist lets a complex
  credentialed XHR read responses and forge with custom headers.
- **User-Agent quirk** — some apps skip the anti-CSRF check for mobile/tablet UAs; try one.
- **Token exfiltration** — if the token is unavoidable, steal it via **XSS** / dangling-markup and
  submit (the multi-iframe/AJAX token-steal PoCs are in `poc_templates.html`).
- **Browser-to-localhost** — desktop agents / dev servers / routers on `127.0.0.1`/`localhost`/RFC1918
  often trust loopback: no token, permissive/substring Origin, JSON endpoints that also take
  `text/plain`. Probe with a `fetch()` to the local service (example in `json_and_cspt2csrf.txt`).

## Validation & false positives

- **Prove it fires cross-site with the victim's creds** — a working auto-submit PoC that changes state
  in a *separate* authenticated session (not your attacker session), then re-read to confirm the change
  persisted. For blind CSRF, confirm the side effect.
- **`SameSite` reality** — `SameSite=Lax` (Chrome default) still allows **top-level GET navigations**
  (links, form GETs), so GET-based CSRF often survives Lax; `Strict` blocks cross-site sends. A cookie
  without `SameSite` on a modern browser gets Lax-by-default — factor that in before claiming a POST
  form CSRF works.
- **Self-attack trap** — token/cookie bound to *your* session means your PoC just attacks yourself; not
  a finding. Double-submit/cookie-set bypasses only count if you can plant the value in the **victim's**
  browser (CRLF, subdomain).
- Not CSRF: a request needing a header the browser can't forge and CORS won't allow; an action with a
  re-auth/captcha gate; a token that is genuinely session-bound and validated on every verb.

## Tools

`XSRFProbe`, `csrf-poc-generator`, **Burp → Generate CSRF PoC**, `eval-villain` (instrument fetch/XHR
sinks), `CSPTBurpExtension` (source→path-sink correlation). `scripts/gen_poc.sh` builds an
auto-submitting HTML form PoC from a method + URL + params.

## Reporting Notes

Give the exact endpoint + effective method, **which defense was missing or bypassed** (and how — removed
token / global-pool token / method flip / Referer lookalike / preflight-free content-type), a **working
self-contained PoC**, and proof the action **persisted for a different account**. Score by the action's
impact (email/password/role/payment/2FA = high–critical; like/logout = low) and note any chain
(login-CSRF→XSS, stored CSRF, CSPT2CSRF). CWE-352.

---

Supporting files:
- `payloads/poc_templates.html` — PoC gallery: auto-submit POST/GET, iframe, `text/plain` JSON, CRLF
  cookie-set (double-submit), login-CSRF, clickjacking test, token-exfil (XSS/iframe/AJAX)
- `payloads/token_bypasses.txt` — token-validation bypass checklist with example requests
- `payloads/header_method_bypasses.txt` — Referer/Origin, method-override (`_method`/headers), HEAD,
  content-type/preflight bypasses
- `payloads/json_and_cspt2csrf.txt` — JSON CSRF, client-side CSRF / CSPT2CSRF upload gadgets, browser-to-localhost probes
- `wordlists/target_actions.txt` — high-value state-changing actions to prioritize (impact-ranked)
- `scripts/gen_poc.sh` — generate an auto-submitting HTML PoC from a raw request

`csrf-agent` reads this file first, then these directories. Confirm PoCs in a real browser
(`agent-browser`/playwright) with a separate victim session; never run destructive actions on real
accounts without authorization.
