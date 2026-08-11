---
name: idor
description: Insecure Direct Object Reference / Broken Object-Level Authorization (BOLA) — detection, ID enumeration (predictable and unpredictable/UUID), the full parameter-manipulation & bypass catalog, blind detection, modern surfaces (GraphQL/gRPC/presigned-URLs/MFA/websocket), exploitation, validation, and chaining.
---

# IDOR (Insecure Direct Object Reference / Broken Object-Level Authorization)

The application uses a client-supplied identifier to fetch/modify an object but doesn't verify the
requester is authorized to access *that specific object* — only that they're authenticated, or that
they hold *a* role, without checking the object belongs to them / their tenant. Payoff: horizontal
or vertical escalation, mass data exfiltration, account takeover.

> **Seeded + expanded.** Core mental model and highest-value patterns captured from a practitioner's
> methodology; breadth from HackTricks IDOR and the SnailSploit offensive-checklist. Companion
> function-level content: [`../bfla/README.md`](../bfla/README.md) — the two are tested together.
> `idor-agent` verifies its **two accounts + two sessions** and reads `endpoints.md` before starting.

## The core mental model: what does the backend validate *on*?

Before crafting anything, ask one question of every ID-bearing request: **what is the backend
actually checking?** You're reasoning about the *structure* of the authorization logic, not the
source. The productive failure modes:

- It checks **"is the requester an admin?"** but not **"an admin *of the org that owns this
  object*?"** → an admin/owner of a *different* organization can access the object. Highest-yield.
- It validates the **session identity** but the endpoint takes a **separate id parameter** that
  overrides it (`/api/users/{id}` returns whoever's id you pass; the cookie only means "logged in").
- The request carries **two identifiers** and it validates the wrong one (see Multi-parameter gap).

Infer what's validated from the request itself: which of the auth header / cookie / body id does
flipping each one actually change the response? That tells you where the check is — and isn't.

## The loop (two accounts)

Two accounts per role, one **attacker** and one **victim** → discover features that return/modify
sensitive data → intercept those requests → **swap the IDs** keeping your own session/token → if you
reach or change the victim's object, it's IDOR. If it seems immune, try the **bypasses** below
(encoding, method/type change, supplying an id where none is asked). Watch for **information leaks**
in exports/emails/notifications — an id leaked now is an IDOR input later.

## Attack Surface

**Where identifiers live** — path (`/api/user/1234`, `/files/<uuid>`), query (`?id=42`,
`?invoice=2024-00001`), body/JSON (`{"user_id":321}`), headers/cookies (`X-Client-ID: 4711`), and
**JWT claims** (`sub`, `org_id`) / signed cookies (tamper if the server re-trusts them). Prefer
read/update endpoints (GET/PUT/PATCH/DELETE).

- **Multi-tenant apps** — anything scoped to an org/workspace/tenant (the cross-org pattern above).
- **Shared-resource actions** — share/invite/move/rename/shortcut, where the object id travels.
- **Ids that appear in responses** — one endpoint leaks an id (member/connection/node id) that's the
  missing input for an IDOR on a *different* endpoint. Always note ids a response hands you.
- **Modern surfaces**: GraphQL `node(id:)` / id args in queries+mutations (per-field authz — see
  [`../../protocols/graphql/`](../../protocols/graphql/README.md)); **gRPC/protobuf** (ids in binary
  — `grpcurl`, fetch `.proto` if reflection on); **cloud presigned URLs** (S3/GCS/Azure — tamper the
  `Key=`/object path, replay cross-tenant); **observability** (`/api/v2/traces`, Jaeger/Zipkin spans
  leak user ids); **OAuth/OIDC** (`state`/`code`, PKCE); **2FA/MFA** (`/api/users/{id}/totp-secret`,
  backup-codes, disable-2fa); **notifications/webhooks**; **websocket/socket.io room ids**.
- **High-impact endpoints** to prioritize — see `wordlists/high_impact_endpoints.txt`.

**Not IDOR-testable this way:** an endpoint returning *your* data purely from your session with **no
id in the request** (`/me`) — swapping sessions just returns the attacker's own data.

## Detection

### Identifier manipulation

- **Direct change** — `id=1` → `id=2`; sequential ids are trivially enumerable, but the bug is the
  *missing check*, not the guessability — prove it by reaching another account's object.
- **Add a missing id** — a request without one may honor it: `GET /api/messages` →
  `GET /api/messages?user_id=<victim>`. Infer the param name from other requests or `arjun`.
- **GUID/UUID replacement**, **decode-then-modify** (base64/hex → change → re-encode), **numeric↔
  non-numeric** substitution, **parameter-name replacement** (`album_id`→`account_id`).
- **Shape tricks** — array wrapping `{"id":19}`→`{"id":[19]}`, JSON object wrapping
  `{"id":111}`→`{"id":{"id":111}}`, array/object element swaps, JSON Patch/Merge-Patch bodies.
- **File-type manipulation** — append `.json`/`.xml`/`.config`; `/resource/123` vs `/resource/123.json`
  can differ (esp. Rails). **Wildcards** — `/api/users/*` (rare, cheap to try).
- **Multi-parameter validation gap** — when a request carries two ids (e.g. a `folder_id` you *can*
  access plus a target object), and a direct attempt is denied, check *which* id the backend
  validated. Put **your own** accessible id in the validated slot and the target in the other — a
  "create document" you're not allowed to do may succeed if it only checks `folder_id` and you point
  it at *your* folder. Always know how many ids the request carries and which you legitimately control.
- **Don't stop at 1/2/3 "not found".** Ids often start high (first ticket `1000`, not `1`); sweep a
  wide range before concluding. (A real support-ticket IDOR only surfaced near id ~53 of a *large*
  random space, and again only after climbing past the low numbers on a sequential endpoint.)

### Finding *unpredictable* / UUID ids (still valid bugs — don't dismiss them)

An id you can't guess isn't safe if you can **leak** it or it's **not actually random**:
- **UUID analysis** — a `v1` UUID is time+node based (predictable clock) → forgeable for
  reset-tokens etc.; watch for **fixed UUIDs** (`00000000-…`, `11111111-…`) used for admin/test
  accounts. Read the version digit.
- **Harvest leaked ids from archives/OSINT** — Wayback CDX, AlienVault OTX, URLScan, CommonCrawl,
  VirusTotal; automate with `waymore`/`gau`/`waybackurls` + a UUID regex. Also GitHub search, the
  `Referer` header, and "Sign in with" OAuth buttons leaking org UUIDs. Exact queries in
  `payloads/leaked_id_sources.txt`. Leak an *old* id and you can often brute the ones after it.
- **Leak from the app itself** — list/search/autocomplete APIs, error messages, GraphQL error
  suggestions, analytics/log endpoints, and any endpoint that *translates* an identifier (email→GUID).

### Blind detection

Compare responses between valid/invalid ids for subtle diffs (size, timing, error string); **OOB** —
inject a tracking URL into a modifiable param and watch for a callback; **cache/existence oracle** —
`ETag`/`Last-Modified`/`If-None-Match` and CDN cache keys can confirm an object exists without full
access. **Error-message oracle** — endpoints that answer "User not found" vs "File does not exist"
vs a validation error let you enumerate users/files (`ffuf -fr 'User not found'`).

### Replay-and-diff at scale

To cover a whole `endpoints.md` instead of hand-checking each: use the Autorize-equivalent
replay-and-diff in [`../../methodology/agent_tooling.md`](../../methodology/agent_tooling.md) —
capture the victim's requests, replay each with the attacker's session, flag the ones returning the
victim's data. This is the primary technique for `idor-agent`'s two-identity sweep.

## Enumeration (agent-executable — heavy sweeps run on the VPS)

Integer sweeps, combinatorial two-id fuzzing, and username/file oracles are `ffuf`/`curl`/Python,
not Burp — examples in `scripts/enum_ids.sh`. Anything wordlist-driven or firing many requests runs
on the **VPS** (metered local link — see the VPS rule in `agent_tooling.md`); keep your valid session
while incrementing ids.

## Bypass techniques (when the direct swap is denied)

Catalog with concrete forms in `payloads/manipulation_bypass.txt`:
- **ID obfuscation** — hashed (collect legit hashes→map), encoded (decode base64/hex, modify,
  re-encode), encrypted (spot the pattern).
- **HTTP method switching** — `GET /api/users/123` → `POST`/`PUT`.
- **Content-Type manipulation** — `application/json` ↔ `application/xml`.
- **HTTP Parameter Pollution** — `?id=attacker&id=victim`, `user_id[]=attacker&user_id[]=victim`;
  **JSON duplicate keys** — `{"user_id":"attacker","user_id":"victim"}` (parser-dependent). Full
  technique (per-technology first/last parsing, JSON key-collision) in
  `../../methodology/parameter_pollution.md`.
- **Mixed-case / path normalization** — `/ADMIN/…`, dot-segments, `%2F`; **path traversal in the id**
  — `POST /users/delete/MY_ID/../VICTIM_ID`.
- **Outdated API version** — `/v3/users/123`→403 but `/v1/users/123`→200.
- **Request smuggling** (advanced) — inject a victim id into the back-end request when the front-end
  strips it.
- **Mass-assignment flavor** — add fields not in the schema (`"role":"admin"`, `"user_id":"victim"`,
  `"is_admin":true`), test `camelCase`/`snake_case`/`UPPER` variants and nested objects. (Overlaps
  `../mass_assignment/`.)

### Path & encoding tricks (ordered cheap→noisy)

- **Trailing slash / path normalization** — some auth checks run on normalized paths, others don't:
  `/api/v5/users/99`→403 but `/api/v5/users/99/`→200. Try adding and removing the trailing slash.

- **Double-slash / obfuscated separators** — routers and proxies sometimes collapse duplicate
  separators: `/api/v5/users/99`→403 but `/api/v5//users//99`→200. Also try `/.`, `//.` variations
  — quick to test.

- **Version downgrade (legacy endpoints)** — older API versions often miss modern authz checks:
  `/api/v5/users/99`→403 but `/api/v2/users/99`→200. Try `v4`, `v3`, `v2` — especially on apps
  that ship multiple API versions simultaneously.

- **Subpath / endpoint variant** — different controllers can apply inconsistent rules; try
  `/api/v5/users/99/profile`, `/api/v5/users/99/details`, `/info`, `/summary` when the base path
  is blocked.

- **Multi-ID / filter parameter abuse** — list endpoints that accept filters or comma lists can
  leak other records: `/api/v5/users?where=id:100,99` returns both. Try `ids[]=…`, `where` filters,
  comma-separated values.

- **Query param vs path** — same resource accessible through different routes with different checks:
  `/api/v5/users/99`→403 but `/api/v5/users?id=99`→200. Test the id in path vs query string.

- **Type confusion (string vs integer)** — different parsing code paths may treat types differently:
  `/api/v5/users/99`→403 but `/api/v5/users/"99"`→200 or `/api/v5/users/abc99`→200. Try quoting
  numbers, adding alpha prefixes, or sending the id in a JSON body instead of the path.

- **Leading zeros / hex / alternate numeric formats** — numeric parsing quirks:
  `/api/v5/projects/099`→200, `/api/v5/projects/0x63`→200. Test `099`, `0xNN`, `0NNN` where the
  server does numeric comparisons.

- **Null byte / control characters (`%00`)** — some parsers truncate on control characters and
  ignore trailing validation: `/api/v5/projects/99%00`→200. Try `%00` and other control encodings
  when the server doesn't sanitize them.

- **Header / proxy-based bypass** — reverse proxies sometimes honor headers that alter internal
  routing or auth decisions (test within program rules — can be noisy):
  ```
  GET /api/v5/admin/99
  Host: target
  X-Original-URL: /api/v5/admin/100
  → 200 (if proxy honored the header)
  ```
  Also try `X-Rewrite-URL`, `X-Forwarded-For`, `X-Custom-IP-Authorization`.

- **Unicode / encoded-space trick ← high-yield** — introduce an encoded space (`%20`) or subtle
  encoded character around the id so different layers normalize it differently:
  `/api/v1/projects/99`→403 but `/api/v1/projects/99%20`→200. Variants: `%20` before the id,
  trailing `%20`, `%20/`, `%09`, combined with version downgrade or trailing slash. Works because
  one layer sees `99%20` as `99` (trailing space) while another strips/normalizes it — sidestepping
  the auth hook. This one gives real high-impact bugs repeatedly.

- **Composite / chained variants** — when a single trick fails, combine two or three:
  `/api/v2/projects/99%20/`→200 (version downgrade + encoded char + trailing slash). Work through
  the list systematically before concluding an endpoint is protected.

### Quick-reference bypass checklist

Start with the cheapest / lowest-noise and escalate:
1. Trailing slash, double slash, subpath variants, query param vs path.
2. Version downgrade (`v5`→`v2`→`v1`).
3. Type/format tricks — strings, leading zeros, hex.
4. Encoding tricks — `%20` (trailing), `%00`, `%09`, combined forms.
5. Parameter tricks — HPP, array/JSON pollution, add a missing id param.
6. Combine two or three tricks when single tests fail.
7. Log request + response (status + body snippet) — that's your PoC.

### طرق تجاوز الـ Object Level Authorization — مرجع سريع

| التقنية | مثال |
|---|---|
| **إضافة Parameter** | `GET /api_v1/messages`→401 vs `?user_id=victim_uuid`→200 |
| **HTTP Parameter Pollution** | `?user_id=ATTACKER_ID&user_id=VICTIM_ID` |
| **Array pollution** | `?user_id=YOUR_ID[]&user_id=VICTIM_ID[]` |
| **إضافة `.json`** (Ruby apps) | `/user_data/2341`→401 vs `/user_data/2341.json`→200 |
| **API Version قديمة** | `/v3/users_data/1234`→403 vs `/v1/users_data/1234`→200 |
| **تغليف الـ ID في Array** | `{"id":111}` → `{"id":[111]}` |
| **تغليف الـ ID في JSON Object** | `{"id":111}` → `{"id":{"id":111}}` |
| **JSON Parameter Pollution** | `{"user_id":<legit_id>,"user_id":<victim_id>}` |
| **Wildcard** | جرب `*` بدل الـ ID (نادر، لكن أحياناً بيشتغل) |
| **Numeric ID enumeration** | اختبر مدى واسع من الأرقام — مش تخمين عشوائي |
| **تبديل مسار الـ Role** | `/api/users/myinfo` → `/api/admins/myinfo` |
| **تغيير HTTP Method** | GET → POST → PUT |
| **Encoded-space trick** | `/projects/99`→403 vs `/projects/99%20`→200 |
| **أداة:** Burp Extension **Autorize** | أتمتة الفحص بجلسات مختلفة |

## Exploitation & Validation

- Use only the two authorized test accounts. Prove the boundary with *your* accounts — never read a
  real third party's data.
- Test **read AND write/update/delete/move/rename/share** on the same object — write-path BOLA is
  usually higher severity. Try create/update/delete even on endpoints that *look* read-only (price
  change via `PUT`).
- A `200` with a *different* length than the victim's isn't automatically "not vulnerable" — fields
  may be filtered; read it.
- Check **mobile API** endpoints and **older API versions** for the same object (they often differ),
  and parallel admin endpoints (`/api/users/myinfo` vs `/api/admins/myinfo`).

## Severity escalation — before you report

Don't file at the first working level. Climb:
1. Works against the role just below the owner → baseline.
2. Works against a *lower* role → higher.
3. Works, request takes an id, **from an account entirely outside the org** → higher still; with
   sensitive data (PII, financial, credentials) this is often P1/Critical.
Report at the **highest severity you can actually demonstrate**. (See
[`../../methodology/validation.md`](../../methodology/validation.md),
[`../../methodology/reporting.md`](../../methodology/reporting.md).)

## Chaining & escalation

- **IDOR + information disclosure** — when the IDOR needs an unguessable id, find a leak (a user-list
  API, a response that hands you the id) and feed it in.
- **IDOR + Stored XSS** — if the IDOR lets you modify data other users view (profile name, comment),
  plant an XSS → cross-user stored XSS.
- **Feature abuse** — add items to another user's cart, trigger actions on their behalf, exhaust
  resources tied to their account.

## False Positives

- Reachability ≠ IDOR: an endpoint returning your *own* data on a session swap is correct.
- Intentionally public/shared objects (link-shared docs, public listings) accessed "cross-account"
  are by design — check the feature's intended access model first.
- Two test accounts that are actually in the same org/tenant by design.
- A replay-diff "BYPASSED" is a *heuristic* (status + length) — confirm the data is the victim's and
  sensitive, not a shared template or a generic 200; a cacheable `200/304` can mislead.

## Impact

Unauthorized read/modify/delete of other users'/tenants' data (PII, financial, documents, messages);
account takeover when the exposed object carries credentials/tokens/reset material. Cross-org object
access on multi-tenant SaaS is typically high/critical; sequential ids → mass breach.

## Reporting Notes

State the exact two authorized accounts (and their orgs), the exact id swapped, the exact data or
action exposed, whether read or write, and horizontal vs. vertical vs. cross-org. Report at the
highest demonstrated severity per the escalation ladder.

## Tools (agent-executable — no Burp GUI)

Autorize/AuthMatrix → the replay-and-diff in `agent_tooling.md`; `arjun` (hidden id params);
`kiterunner` (IDOR-prone API endpoints); `ffuf`/`curl`/Python (id sweeps, on the VPS); `waymore`/`gau`
(leaked ids); `grpcurl` (gRPC). See `agent_tooling.md` for how each Burp workflow maps to a script.

---

Supporting files:
- `wordlists/id_param_names.txt` — id-bearing parameter names (manipulate / mine with `arjun`)
- `wordlists/high_impact_endpoints.txt` — prioritized IDOR-prone endpoint patterns
- `payloads/manipulation_bypass.txt` — the manipulation + bypass catalog (concrete forms)
- `payloads/leaked_id_sources.txt` — archive/OSINT queries to harvest leaked (UUID) ids
- `scripts/enum_ids.sh` — integer sweep / combinatorial / username-oracle enumeration (run on VPS)

`idor-agent` reads this file first, then `../../methodology/agent_tooling.md`.
