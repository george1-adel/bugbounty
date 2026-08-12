---
name: parameter_pollution
description: Parameter Pollution + JSON Injection — a shared technique reference (not a vuln class, no dedicated agent). Client-side & server-side HTTP Parameter Pollution (duplicate params; per-technology first/last/concat parsing), Server-Side Parameter Pollution (SSPP — injecting into the app's internal API call), and JSON Injection (duplicate keys, key-collision truncation/comments, precedence & number parser mismatches). Read by the idor/bfla/sqli/business-logic testers and the API reference. Organized from HackTricks.
---

# Parameter Pollution & JSON Injection (HPP / SSPP)

A **technique**, not a standalone finding — applied *by* the access-control, injection, and
business-logic testers on any parameter surface (like GraphQL, no dedicated agent). The core idea:
**two components parse the same input differently** (front-end/WAF vs back-end, or app vs internal
API, or deserializer vs serializer), and you exploit the disagreement.

## 1. HTTP Parameter Pollution (HPP)

Add/duplicate a parameter so the layer that *checks* it and the layer that *uses* it disagree:
```
# banking: charged to accountC instead of accountA
/send/?from=accountA&to=accountB&amount=10000&from=accountC
```
**Real impact** (route the finding to the class): password reset / **OTP** (server generates the code
for the *first* email but delivers to the *last* → OTP to attacker); **API-key update** (server stores
the *last* `api_key` → attacker controls the victim's key); 2FA settings, transactions.

**Per-technology parsing (which value wins; `name[]` array support) — from the 2024 HPP research:**
| Stack | picks | `name[]` |
|---|---|---|
| PHP / Apache | **last** | array; ignores after `%00` in the name; `_GET` ≠ method |
| Flask / Werkzeug | **first** | no |
| Django | **last** | no |
| Tornado | **last** | no |
| Go (net/http) | **first** | no |
| Ruby / WEBrick | **first** (splits on `&` and `;`) | no |
| Node / Express | concatenates `first,last` | yes |
| Spring MVC / Tomcat | prefers `name` over `name[]`; concatenates `first,last` | yes (POST) |

Identify the stack (Wappalyzer/recon fingerprint) → predict which value the back-end honors → send the
duplicate so the back-end reads *your* value while the front-end/WAF approved the benign one.

**Testing (OWASP WSTG):**
- **Server-side HPP** — duplicate each param in the query/body and observe: concatenate? first? last?
  error? Flip each occurrence and see which changes the response.
- **Client-side HPP** — inject a URL-encoded `&` into a *reflected* parameter (`%26HPP_TEST`) and look
  for a decoded `&HPP_TEST` / `&amp;HPP_TEST` inside generated links or form `action`s (you're
  polluting a URL the page builds from your input).

## 2. Server-Side Parameter Pollution (SSPP) — real bug in its own right

The app embeds your input into an **internal outbound request** to a backend API; inject/override a
parameter in *that* call. Test every input (query, form, headers, URL path). Probes: add a param with
`%26` (`&`), truncate the downstream query with `%23` (`#`), or duplicate to override.
```
GET /userSearch?name=peter%26name=carlos&back=/home
# -> internal:  GET /users/search?name=peter&name=carlos&publicProfile=true
```
**Method (calibrate → inject → diff):**
1. Valid value (`username=administrator`) → normal real response.
2. Broken value (`administratorx`) → `Invalid username`/error → proves the server *processes* it.
3. Inject a new param with a URL-encoded separator — `administrator%26x=y` (also `%23` `#`, `%3f` `?`,
   `%3d` `=`). A **changed** response or `Unknown parameter` / `Parameter not supported` ⇒ likely SSPP.
4. **Exploit** by fuzzing the injected parameter *name* (Intruder/`ffuf`) against the internal API's
   real params — override `limit`, `fields`, `role`, `publicProfile`, `filter`, … `%23` can comment
   out trailing internal params.
(Same technique appears in `../protocols/api/README.md`. When a backend field gets overridden, pivot
to `../vulnerabilities/idor/` write-side or the injection classes.)

## 3. JSON Injection (deserializer ≠ serializer)

> For the deeper parser-layer version of this — Go struct-tag over-binding, case-insensitive /
> unicode-fold key matching, cross-**service** (Go-proxy vs Python-authz) mismatch, JSON/XML/YAML
> format-confusion polyglots, and the SnakeYAML/libyaml/RapidJSON CVEs — see the sibling reference
> [[parser_differentials]].

When a JSON body passes through two parsers, make them read different keys/values:
- **Duplicate keys** — `{"test":"user","test":"admin"}` — front-end trusts the first, back-end uses
  the second (or vice-versa). Great for `{"user_id":"me","user_id":"victim"}` / `{"role":"user","role":"admin"}`.
- **Key collision (truncation / bad chars)** — the front-end mis-parses a key so it looks like a
  *different* key, but the back-end keeps it as `test`. Front sees `test=1`, back sees `test=2`:
  ```
  {"test":1, "test\r":2}          # raw \x0d byte after the key
  {"test":1, "test\ud800":2}      # lone surrogate
  {"test":1, "test"":2}           # extra quote
  {"test":1, "te\st":2}           # stray backslash
  ```
  Same trick to **bypass value restrictions**: `{"role":"administrator\r"}`, `{"role":"administrator\ud800"}`,
  `{"role":"administrator""}`, `{"role":"admini\strator"}` — back-end reads a clean `administrator`.
- **Comment truncation** — parsers that (mis)handle `/* */` split the object differently:
  `{"description":"x","test":2,"extra":/*, "test":1, "extra2":*/}` → GoJay sees `test=2` while
  JSON-iterator sees `test=1`; likewise GSON (comments off) vs Ruby simdjson (comments on) diverge.
- **Precedence (deser vs ser)** — `obj={"test":1,"test":2}` → `obj["test"]==1` but
  `obj.toString()=="{\"test\":2}"` (auth check reads one, logging/forwarding emits the other).
- **Number parsing** — a huge int like `9999...9` decodes to different values across parsers
  (`9.99e95`, `1E+96`, `0`, `9223372036854775807`) → precedence/limit-check mismatches.

## Finding parameter surfaces

- **JS bundles** — grep for `fetch(`, `axios(`, `XMLHttpRequest`, and param names (`reset_token`,
  `email`, `field`, `username`, `role`, `admin`, `include`). (Use `jsluice`, see
  `../reconnaissance/attack_surface_mapping.md`.)
- **API docs** — `swagger`/`openapi.json`/`api-docs` list params the frontend never sends.
- **Response-diff discipline** — don't only look for `200`; watch body **size** (`+15 bytes` can be the
  only tell), JSON shape, error messages, response **time**, and headers.

## Where findings route

Access-control HPP/JSON dup-keys → `../vulnerabilities/idor/`, `../vulnerabilities/bfla/`; WAF/filter
bypass → `../vulnerabilities/sql_injection/payloads/waf_bypass.txt`, XSS; auth/OTP/2FA → the auth
family + `business_logic`; SSPP over-fetch/override → `../protocols/api/README.md`. Confirm with the
calibrate→inject→diff flow (repeated) — a duplicate that changes nothing isn't a bug; the disagreement
is.
