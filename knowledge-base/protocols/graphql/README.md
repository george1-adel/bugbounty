---
name: graphql
description: GraphQL testing (shared reference) — discovery/fingerprint, introspection (+ bypass & schema reconstruction when disabled), per-operation access-control testing, argument-injection over-fetching, authorization bypass (chained ops / variable injection / ATO), CSRF & WebSocket hijacking, alias/batching rate-limit & brute-force bypass, Upload-scalar abuse, and DoS classes. Read by the idor/bfla/injection/file-upload agents when the target speaks GraphQL. Organized from a practitioner methodology + HackTricks.
---

# GraphQL Testing (shared reference)

GraphQL isn't a vulnerability class of its own here — it's a **transport** the target may use, and it
changes how you test the classes that ride on it (IDOR, BFLA, injection, mass assignment, file
upload). Any tester agent that finds the target speaks GraphQL reads this alongside its own class
file. One endpoint (`/graphql`), many **operations** (queries + mutations), each with its own authz
and fields.

## Discovery & fingerprint

- **Find the endpoint** — content-discovery for `/graphql`, `/graphiql`, `/graphql.php`,
  `/graphql/console`, `/api`, `/api/graphql`, `/graphql/api`, `/graphql/graphql` (list in
  `payloads/discovery_paths.txt`).
- **Confirm it's GraphQL** — the universal query `query{__typename}` → `{"data":{"__typename":"Query"}}`.
- **Fingerprint the engine** — `graphw00f` (`python3 ~/graphw00f/main.py -d -f -t <url>` on the VPS);
  the engine (Apollo, graphql-java, async-graphql, HotChocolate…) tells you which default weaknesses
  and CVEs to check (see Recent CVEs).

## Introspection (map the whole schema)

If enabled, introspection dumps every type/field/argument. Full query in
`payloads/introspection.graphql` (delete the `onOperation`/`onFragment`/`onField` lines if it won't
run). Quick ones: `{__schema{types{name,fields{name}}}}` and the args variant
`{__schema{types{name,fields{name,args{name,description,type{name,kind,ofType{name,kind}}}}}}}`.
Visualize with **GraphQL Voyager**. Also probe error verbosity: `{}`, `{__schema}`,
`{thisdefinitelydoesnotexist}` — verbose errors leak schema.

## Introspection disabled → bypass / reconstruct

- **Regex-filter bypass** — a filter keying on `__schema` often misses whitespace/newline/comma:
  `{"query":"query{__schema\n{queryType{name}}}"}`. Try **GET** or **POST
  `x-www-form-urlencoded`** (the block may only cover JSON POST), and **WebSockets**
  (`new WebSocket("wss://target/graphql","graphql-ws")` sending a `__schema` query — can dodge a WAF).
- **JS preloaded queries** — DevTools → Sources → "Search all files" for `file:* query` / `file:*
  mutation`; the app ships its operations in the bundle.
- **Reconstruct from errors** — `clairvoyance` (on the VPS) and InQL's error-based bruteforcer rebuild
  the schema from error feedback (`Field 'x' not found on type 'Y'`, `Did you mean …?`, type-mismatch
  errors leak the real type). A wordlist of generic + app-specific names maps large chunks of the
  schema without introspection.

## Per-operation access-control testing (the core)

A single URL hides dozens of functions, each with its own authorization. **Test every operation
individually, not "the endpoint."** Enumerate the queries/mutations the app uses (captured traffic +
JS bundle — see `../../reconnaissance/attack_surface_mapping.md`), and replay each under the
**lower-role / attacker session** using the replay-and-diff in
[`../../methodology/agent_tooling.md`](../../methodology/agent_tooling.md). Operation names telegraph
value (`getUsers`, `deleteWorkspace`) — hit the high-value ones first.

## Argument injection — over-fetching (highest-value GraphQL pattern)

**What an operation returns is controlled by its *arguments*, not just its name.** The UI sends only
the arguments it needs; the schema often accepts *more*. Send the extra ones → get data the UI never
exposes:
- Pull the operation's **full argument list from the JS bundle** (the app ships more than it uses),
  then send them all.
- Try authorization-relevant args explicitly: `isAdmin:true`, `role:"ADMIN"`, `includeAll:true`,
  membership/scope args, id args pointing at another user's/org's object.
- Empty-string search trick (`theusers(description:""){username,password}`) can dump everything.
- A thin-but-nonempty response is the signal to go find the full arg set in JS and re-send with all.

## Authorization bypass

Many resolvers check **authentication but not authorization**:
- **Variable injection → data leak / ATO** — modify an operation's variables to read/modify another
  account: `mutation updateProfile($username:String!,$data:...){updateProfile(username:$username,...)}`
  with the victim's username → account takeover. (Real H1: querying `users(){nodes{email,
  otp_backup_codes,facebook_user_id,...}}` and paginating `users(after:"<cursor>")` leaked all users'
  PII — broken object/field-level authz.)
- **Chained-operation bypass** — a weak auth flow that "only runs `forgotPassword`" can be bypassed by
  appending a second operation (e.g. `register`) in the same document.
- **IDOR** → id-bearing arguments / `node(id:)` (real H1: editing a certification `id` in the mutation
  deleted *other* users' records). See `../../vulnerabilities/idor/`.
- **BFLA** → role-gated mutations tested with a lower-role session (`../../vulnerabilities/bfla/`).

## CSRF & WebSocket hijacking

GraphQL requests are usually `POST application/json`, but **most endpoints also accept
`x-www-form-urlencoded`** (and some accept **GET**) — a simple request → no preflight → **CSRF** if
there's no token (state-changing mutations via a crafted form/GET). Cookies without `SameSite`
default to Lax (sent on top-level GET navigations). **Cross-site WebSocket hijacking (CSWSH)** — if
the WS auth rides on unprotected cookies, an attacker page can open the socket and act as the user.

## Rate-limit & brute-force bypass (aliases / batching)

- **Aliases** let you run the same field many times in one HTTP request — bypasses rate limiters that
  count *requests* not *operations* (brute-force discount codes, OTPs, creds).
- **Array/query batching** — send `[{query...},{query...},...]`: many login attempts (different
  cred pairs) in **one** request slip past external rate monitoring (Wallarm batching attack).
- **APQ is NOT a safelist** — send only the hash; on `PersistedQueryNotFound` resend with the full
  query and many servers execute+cache it. So introspection/aliases/brute-force still work even with
  APQ "on". (`payloads/auth_bypass.txt`.)

## File upload abuse (`Upload` scalar / multipart)

Whenever you see `scalar Upload`, `multipart/form-data`, or mutations like `uploadAvatar`,
`createMediaItem`, `import*` — test beyond basic validation (and route to
`../../vulnerabilities/file_upload/`):
- **CSRF via multipart** — `multipart/form-data` is a simple request → cross-origin upload without
  preflight, even if the app claims "JSON only" elsewhere.
- **Upload variable reuse / orphan parts** — reference one file var in several args, or send unused
  extra parts → double reads / memory pressure / disk exhaustion. Curl PoC in
  `payloads/upload_abuse.txt`.
- WPGraphQL `createMediaItem` took attacker `filePath` URLs → **SSRF → RCE** (CVE-2023-23684).

## DoS classes (prove minimally — never actually take a live target down)

Query complexity with **no depth/complexity/cost limits**: **alias overloading** (same field via
1000 aliases), **array batching**, **directive overloading** (`@include(if:true)` repeated, or a
custom directive), **field duplication**, and **`@defer`/`@stream` incremental-delivery amplification**
(thousands of tiny deferred fields → huge response, bypasses body-size WAF rules). `graphql-cop`
(`python3 ~/graphql-cop/graphql-cop.py -t <url>`) tests all of these. **On a live program: confirm
the vector with a tiny count and stop — do not run a real DoS.** Tests in `payloads/dos_tests.txt`.

## Recent CVEs (fingerprint the engine, then check the version)

async-graphql <7.0.10 (directive-overload DoS, CVE-2024-47614); graphql-java (recursive-fragment
depth/complexity bypass, CVE-2024-40094 — Spring Boot/Netflix DGS/Atlassian); WPGraphQL ≤1.14.5
(`createMediaItem` SSRF→RCE, CVE-2023-23684); @apollo/gateway <2.10.1 (fragment fan-out planner DoS,
CVE-2025-32031). Defensive middleware `graphql-armor` blocks most of these.

## Content-Type gotcha

Some endpoints reject plain `application/json` and require an exact content type (a vendor GraphQL
media type). A malformed content type returns 401/403 and *looks* protected when it's just a bad
request — match the exact `Content-Type` the app uses before concluding an operation is protected.

## Tools (agent-executable, on the VPS)

`graphw00f` (engine fingerprint), `clairvoyance` (schema w/o introspection), `graphql-cop`
(misconfig/DoS scanner), `GraphQLmap` (`~/GraphQLmap`, CLI injection), InQL/GQLSpection, `batchql`,
`GraphCrawler`, `graphql-path-enum`. GUI: GraphiQL / Altair / Voyager.

## Reporting — one report per operation

Every operation shares one URL but is **distinct code with a distinct fix** — file a **separate
report per vulnerable query/mutation** (separate finding, separate bounty). Don't bundle several into
one because they share `/graphql`. (See `../../methodology/reporting.md`.)

## Validation

- A replay-diff "BYPASSED" on an operation is a heuristic — confirm the returned data is the victim's
  and genuinely not authorized for the attacker's role (not shared/public).
- For argument-injection over-fetch, confirm the *extra* fields are actually sensitive and actually
  absent from what the attacker's role should see.
- DoS: prove the *vector* (limits absent) with a small count; don't degrade the live service.

---

Supporting files:
- `payloads/introspection.graphql` — full + quick introspection queries (`__typename` universal probe)
- `payloads/discovery_paths.txt` — GraphQL endpoint paths for content discovery
- `payloads/introspection_bypass.txt` — regex/GET/form/WebSocket bypasses when introspection is blocked
- `payloads/auth_bypass.txt` — chained-op bypass, variable-injection ATO, batching/alias brute-force, APQ
- `payloads/upload_abuse.txt` — Upload-scalar multipart CSRF / variable-reuse PoC
- `payloads/dos_tests.txt` — alias/batching/directive/field-dup/@defer DoS probes (authorized, minimal proof)

Read this file when the target speaks GraphQL, then your own class file.
