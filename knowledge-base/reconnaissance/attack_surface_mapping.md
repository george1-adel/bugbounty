---
name: attack_surface_mapping
description: Attack surface mapping methodology used by recon-agent before any vulnerability testing begins
---

# Attack Surface Mapping

`recon-agent` reads this file first, for every engagement. This is where your own recon
methodology goes — the structure below is a starting point, replace/extend the bracketed
sections with your own approach and preferred tools.

## How Recon Starts (by Scope Type)

How `recon-agent` gets to work depends on the engagement's scope type (`CLAUDE.md` Step 0), and
this is decided before `recon-agent` is even spawned — it's the orchestrator's dispatch decision,
not something `recon-agent` figures out on its own:

1. **Wildcard / open scope**: the orchestrator spawns `subdomain-enum-agent` *first*, as a
   preliminary step, against the wildcard pattern. Once it reports back a subdomain list
   (`state/attack-surface/subdomains.txt`), the orchestrator spawns `recon-agent` with that list
   as its starting asset set. `recon-agent` never enumerates subdomains itself in this case —
   it receives an already-collected list and goes straight into per-asset mapping (endpoint
   discovery, tech fingerprinting, auth flow mapping) across it.
2. **Single domain (or an explicit, non-wildcard domain list)**: no preliminary agent — the
   orchestrator spawns `recon-agent` directly against the given domain(s). `recon-agent` works
   entirely on its own here, applying this file's full methodology (Asset Discovery, Endpoint &
   Parameter Discovery, Technology Fingerprinting, Auth Flow Mapping — whichever sections are
   relevant) directly to what it was given, with nothing to delegate.
3. **Pre-collected subdomains (user-supplied file/directory)**: same shape as case 1's outcome —
   `recon-agent` is spawned directly with that file/directory as its starting asset set, no
   subdomain enumeration needed from anyone since the user already did it.
4. **Other**: whatever the orchestrator and user worked out for scope in this case; `recon-agent`
   treats it like case 2 or case 3 depending on whether it was handed a single description to map
   itself or an already-collected asset list.

Cases 1 and 3 look identical from `recon-agent`'s point of view — it doesn't know or need to know
whether its starting asset list came from the user directly or from `subdomain-enum-agent`
running first. That's deliberate: `recon-agent` has exactly one shape of input to handle for
"here's your asset set," regardless of which of the four cases produced it.

## Large lists — classify by status, then batch

When the asset set is large (a thousand-plus hosts, up to 100k), you never deep-map all of it at
once, never load the raw list into context (it lives in files you process with tools), and never
run a broad template scanner across the whole thing (impractical at scale — the orchestrator's
`CLAUDE.md` forbids it). Instead:

1. **`httpx` liveness-classify the whole list** (capture status + `cname` + `-cdn` + `-asn`),
   splitting by response status into a `200`/"has a face" bucket and a non-`200` bucket
   (403/404/other) on disk. Return the orchestrator counts and file paths, not hosts.
2. **Filter out the cloud-infrastructure bulk (it's most of a huge scope).** On a large corporate
   target, commonly ~70–80% of enumerated subdomains are cloud/CDN infrastructure rather than
   distinct applications — CDN edges over a shared origin, generic provider endpoints
   (`*.cloudfront.net`, `*.s3.amazonaws.com`, `*.azurewebsites.net`, `*.elb.amazonaws.com`,
   `*.trafficmanager.net`, …), provider-managed DNS. Detect via the httpx `cdn`/`cname`/`asn`
   fields and set that bulk aside, so batches are drawn from the **real application surface**.
   Two rules that keep this from destroying value:
   - **"Cloud" = redundant infra / CDN edges, not "anything cloud-hosted."** Almost every real app
     is cloud-hosted — keep a distinct application origin even on a cloud IP; only collapse the
     generic/edge/duplicate infrastructure hostnames.
   - **The cloud bucket is where `subdomain_takeover` lives** — dangling CNAMEs to deprovisioned
     cloud resources. Run a takeover check over its CNAMEs and route candidates to the
     `subdomain_takeover` specialist *before* setting the bulk aside. Filtering ≠ discarding the
     takeover surface.
3. The orchestrator then works the remaining application surface in **prioritized 100-host
   batches** (default 70/30 — see its `CLAUDE.md`). You emit each batch on request and run the
   per-host recon below on the batch only.

**Status class → vulnerability class (why the non-200 hosts matter).** The two buckets aren't
"good vs. junk" — they carry *different* attack surface:
- **`200` / has-a-face** — the live application itself: the normal recon + specialist workflow
  (endpoints, params, auth, the vuln classes). Prioritize the worth-testing ones and drop the
  useless (third-party, out-of-scope, parked/blank) — those get no tester at all.
- **non-`200` (403/404/other)** — still valuable, for surface the `200` hosts don't have:
  archived/forgotten endpoints via the **Wayback Machine** and `gau`/`waybackurls` (a 404 today
  was often a live path yesterday), **API** surfaces sitting behind a 403, virtual-host / access
  differences, and takeover-adjacent dangling responses. Include a deliberate slice of these in
  every batch rather than discarding them. **Flag** hosts/paths that answer **403/401** as leads for
  the access-control tester (`bfla-agent`) to attempt bypasses (`../methodology/403_401_bypass.md`) —
  recon only maps and flags these, it never runs the bypasses itself (that's hunting, not mapping).

## Asset Discovery

Authenticate first (see **Auth Flow Mapping** below) so the crawl covers logged-in areas, not
just the public surface — an unauthenticated crawl of an app that's mostly behind a login is a
wasted first pass.

Once authenticated:

1. **Run the crawling tool first.** This is the primary discovery mechanism — collect the full
   set of reachable URLs across the target before doing anything else.
2. **Decompose the target into functional areas** (e.g. authentication, search, checkout,
   profile/account, admin, API, file handling — whatever functions actually exist on *this*
   target, not a fixed checklist) rather than treating discovered URLs as one flat pile.
3. **One directory per function, under `state/attack-surface/<function-name>/`**, with the URLs
   belonging to that function stored in a file there (e.g. `urls.txt`) as they're found — so the
   attack surface map is organized by what the URLs actually *do*, which is what the orchestrator
   and specialists actually need when deciding what to test and how.

4. **Explore at the highest privilege first, and build the role × permission matrix.** Functions
   and options only appear under certain conditions (uploading a PDF may expose different options
   than uploading a text file), so browse the app thoroughly as the *highest* role before mapping
   — hidden functions you never surface are functions no specialist ever tests. Where the app has
   roles/tenants, record the role list top-to-bottom and, per function, who's allowed. Hand this
   matrix to the orchestrator: it's what `bfla-agent`/`idor-agent` need to test adjacent role
   pairs (see `../vulnerabilities/bfla/README.md`). Note the owner-vs-invited-admin nuance —
   same-named roles often differ on security/account-settings actions.

[Your own refinements go here as we continue — e.g. what counts as a distinct "function" on a
given target, how deep/bounded the crawl should be, which crawler(s) to prefer.]

## Endpoint & Parameter Discovery

### Building `endpoints.md` — the master endpoint inventory

The single most important recon artifact for a live application is one file —
`state/attack-surface/endpoints.md` — that holds **literally every endpoint of the application,
deduplicated, and nothing but endpoints**: just the URLs/paths, one per line, a clean corpus
everything downstream draws from. Keep it pure — no parameter notes, no secrets, no commentary in
this file; those live elsewhere (per-function param lists, the JS-analysis outputs, the leads
list). `endpoints.md` is only the endpoints.

Most companies have exactly one host carrying a full production application (a very large company
might have two or three, occasionally more) — that host is where this inventory matters most. A
**main application** = a host with a real login and its own business logic, as opposed to
marketing/static/edge hosts. **Identify and flag the main application(s) explicitly** and report
them to the orchestrator: when there's more than one, the orchestrator works them **one at a time**
with a user checkpoint between each (see `CLAUDE.md` → "Multiple main applications"), so it needs to
know which origins those are. Build the inventory by **unioning every discovery source, then
deduplicating**:

1. **Crawler** — `katana` (and any other crawler you trust) over the *authenticated* app. This is
   the spine of the list. Use every crawling mode available, not one pass.
2. **JavaScript extraction** — pull every path/URL out of the app's JS bundles with `linkfinder`
   (the JavaScript-analysis subsection below is the full treatment — endpoints are only one of the
   three things you mine from JS).
3. **Archives** — `waybackurls` / `gau` for historical/forgotten paths no longer linked anywhere
   live.
4. **The human-eyes pass** — clicking through the running app yourself (next subsection). Not
   optional, and not redundant with the three above.

Then **dedupe** (collapse identical URLs, normalize trailing slashes and obvious `/{id}` variants)
into the one `endpoints.md`.

**Organize the inventory by function.** The app decomposes into functions (see Asset Discovery
above): "profile" is a function; inside it, "change profile photo" is itself a *file-upload*
function; "checkout" is a function; and so on — every feature of the site is a function, and
functions nest. Group the endpoints under the function they belong to (keep the flat master
`endpoints.md` **and** the per-function `state/attack-surface/<function>/urls.txt` files,
cross-referenced). This is what turns a flat URL dump into a dispatch map: a function named "change
profile photo" tells the orchestrator to send `file-upload-agent` (and `ssrf-agent` too if it's
upload-from-URL) at exactly those endpoints, instead of guessing from bare paths.

### The human-eyes pass — click everything, screenshot everything

**Crawlers and JS extraction miss endpoints.** Some routes are only ever built and called after a
real user clicks a specific button in a specific state — they appear in no static bundle and no
crawl. So part of endpoint collection is driving the app the way a human would, through
`agent-browser`:

- **Walk the whole application as a user, and click every button / exercise every function you can
  reach** — every menu item, every form submit, every edit / save / delete / export / share /
  invite / upload action. See the app the way *you* see it in a browser, not the way a crawler
  samples it.
- **Screenshot as you go.** Capture each distinct screen/state. The screenshots are both a coverage
  record (proof of what was actually explored) and how you notice functions with no obvious link —
  a button that only appears after some other action.
- **Record every endpoint each click fires.** Because `agent-browser` routes through Caido, every
  request a click generates is captured — harvest those requests and fold their endpoints into
  `endpoints.md`. The clicks you make by hand are how the JS-invisible endpoints get into the
  inventory at all.
- Do this at the **highest privilege first** (per Asset Discovery), so privileged-only
  buttons/functions are surfaced — a function you never click is a function no specialist ever
  tests.

identical legal-vs-exploit response reported as Possible), never a guessed-id response.

### Capture & replay the REAL request - never hand-craft a complex body
A `400`/format/model error means YOU built the request wrong - it is NOT "tested" and NOT "blocked" (the ledger refuses a tested-mark whose note
admits a format failure; the endpoint stays untested). Get the exact request two ways, then mutate ONE field at a time:
- **From the UI:** for form-model / GWT-RPC / serialized / multi-field JSON endpoints (any create/update action with a complex body), DRIVE the
real action in the browser (submit the form) and CAPTURE the exact request from the proxy/network log (`agent-browser network requests` / Caido
`list_requests`) - method, ALL headers, the FULL body - then REPLAY it unchanged to confirm before tampering.
- **From JS:** if the endpoint's `source` is a JS file, RE-READ that file and extract the COMPLETE request (path, method, headers, every
body/param field), reconstruct a valid request, replay to confirm, then mutate
Record every endpoint's `source` (`endpoints_add(..., source=...)`). For EVERY endpoint THINK first, then exercise the FULL real request and
EVERY parameter (body incl. hidden/model fields, query, path, headers, cookies; arjun for hidden ones) against EVERY attacker pattern -
**especially BAC** - each role, each provided account, no-auth, every id/owner/tenant field (e.g. `org_id` / `tenant_id` / `account_id` / `user_id` )
swapped to a REAL victim's, method swaps, function-level checks. An endpoint is done only once its real request, all params, and full BAC matrix
are actually exercised and judged by EFFECT.
- When he finds 405, he tries more than one method
### Keep extracting endpoints during testing, too

Endpoint discovery doesn't stop when recon ends. Keep pulling URLs out of traffic as work
proceeds — both static extraction (`grep`/`linkfinder` over freshly seen responses) and the
agent's own reading of what the app returns — and fold anything new back into `endpoints.md` so
the inventory stays current for later batches/specialists.

**Capture clean legitimate-request sets for the access-control specialists.** The human-eyes pass
above naturally produces sets of legitimate authenticated requests (say ~10 requests that perform a
real function). Save such a set as an artifact and flag it: it's exactly what `bfla-agent` /
`idor-agent` need to run the **multi-session replay-and-diff** — re-send that same request set under
a *different* session (a second account, a lower role, or none) with a small script and compare the
responses, then reason over the diff. Recon's job is to capture and hand over the clean request set,
**not** to run the replay itself (that's a vulnerability test, and it belongs to the specialists —
see `../methodology/agent_tooling.md`).

### API-specific recon

When the target exposes an API (it almost always does), also apply the API recon in
`../protocols/api/README.md`: the path/subdomain indicators (`/api`, `/v1`, `/swagger`,
`openapi.json`, `api.`/`dev.`/`uat.` subdomains), reading Swagger/OpenAPI docs in full, `shodan`
(CLI is keyed on this machine) for API hosts, Wayback for zombie/old-version APIs, and mining JS for
endpoints+parameter names. Feed anything found into `endpoints.md`.

### Google / OSINT dorking

Handled by the dedicated **`dorks-agent`** (dispatched separately by the orchestrator), not by recon
itself — it runs the curated dork categories **scoped to the target** to surface exposed files,
leaked data, hidden endpoints, and panels, and folds URL hits back into `endpoints.md`. The full
methodology and the WebSearch / Google-CSE mechanism live in `dorking/README.md`. GitHub dorking for
secrets is separate — GitHub code search + `trufflehog` (see `../protocols/api/README.md`).

### JavaScript analysis (high-yield — a distinct source of endpoints, secrets, and request shapes)

The JS bundles are a treasure map. Three things to pull from them:

1. **Endpoints not visible from the crawl.** Extract every URL/path from the JS. These fall into
   useful buckets:
   - Endpoints needing **no auth** at all → test directly.
   - Endpoints needing only a **valid session** (not a high role) → if one lives on a subdomain
     you can log into, reuse *that* session's cookies against it. Watch the trap: an endpoint that
     returns `forbidden` isn't necessarily role-gated — you may just be sending a *guest* cookie
     when it needs an *authenticated* one. Log in and retry with a real session before concluding.
   - Endpoints needing a **specific request shape / `Content-Type`.** Many JS-discovered endpoints
     reject a plain JSON body and require an exact format (e.g. a GraphQL-style
     `application/json`-plus-suffix media type); the wrong shape returns 401/403/forbidden and
     *looks* protected when it's just malformed. Note the expected shape when you record the
     endpoint.
2. **Secrets / leaks.** Grep the JS for API keys, tokens, and credentials — one of the highest-ROI
   recon activities (the source material landed multiple P-severity bugs this way). Do it both
   manually (surest) and with a script:
   - Use a strong regex for key/token shapes, and **account for values containing `.` and `/`** —
     naive regexes stop at the first dot and miss real keys (e.g. a third-party auth header that's
     JSON-ish and starts with two chars + a dot). Match both the old and new value shapes.
   - Give the scanner an option to **inject manual headers/cookies**, so it can reach endpoints
     that only respond to an authenticated session (feed it `state/session.md`).
   - Vet candidate leaks (web search / manual check) before reporting — most regex hits are noise;
     confirm a key is live and in-scope before filing.
3. **Vulnerable client-side functions** — DOM sinks (DOM XSS), client-side filters you can bypass,
   feature flags — surfaced by reading the JS, then handed to the matching specialist as a lead.

Prefer manual reading for the high-value parts (endpoints, secrets); automate the sweep, but don't
rely on automation alone — the manual pass is where the good finds are.

**JS-mining toolchain (the agent-executable "JS Miner" equivalent — no Burp).** Gather every JS file
with `subjs` (or `katana -jc`), then run **`jsluice`** — it extracts URLs, paths, **and** secrets
from JS in one pass, the closest single tool to the JS Miner BApp. For deeper secret hunting add
**`trufflehog`** (filesystem/URL modes, verified secrets) and **`nuclei -t http/exposures`**. Fold
discovered endpoints into `endpoints.md`; route vetted secrets/leaks back to the orchestrator as
candidates. These fetch/scan many files → run on the **VPS** (all installed there). Example:
```bash
subjs -i hosts.txt | anew jsfiles.txt              # collect JS URLs
cat jsfiles.txt | while read u; do curl -s "$u" | jsluice urls -R "$u"; done | anew js_endpoints.txt
cat jsfiles.txt | while read u; do curl -s "$u" | jsluice secrets; done | anew js_secrets.txt
trufflehog filesystem ./downloaded_js/ --only-verified                     # or: trufflehog github ...
```

[Your own additions — crawling depth/bounds, API-spec discovery, parameter mining with `arjun`
(see `../methodology/agent_tooling.md`).]

## Technology Fingerprinting

**Run this FIRST — it's the very first thing recon does on the target**, before auth bootstrap and
mapping, because it feeds `technology-agent` dispatch early. Identify the stack — framework, web/app
server, CMS, notable libraries — **and versions** where you can get them, using the tech-detection
tools (`whatweb`, `webanalyze`/wappalyzer, `httpx -tech-detect`, favicon-hash, header/cookie/error
signatures). This isn't just inventory: it's the trigger for **technology-based dispatch**. When a
technology you fingerprint has a folder under `../technologies/<tech>/`, that's a concrete lead for
the orchestrator to send `technology-agent` at it (see the Technologies category README). So report
each identified technology as a named lead with its version and how you confirmed it — the version
is what drives which known/version-specific issues apply. Detecting that the technology is present
is *your* job here; testing it is the specialist's.

[Your own approach to identifying frameworks, libraries, versions, cloud provider signals —
preferred fingerprinting tools/signatures go here.]

## Auth Flow Mapping

The agent never guesses at authentication or scripts a raw HTTP login blind — it logs in itself,
for real, through the `agent-browser` skill (an actual browser, not a hand-built POST), then
persists that authenticated session so every other agent spawned afterward can reuse it instead
of each one logging in independently.

**Why this works the same way Strix's does, adapted to our architecture.** Strix runs every agent
inside one shared sandbox container with one shared Caido proxy client — a login done by any
agent is automatically visible to every agent through Caido's shared traffic capture, because the
proxy itself *is* the shared session store; there's no separate "session file" in Strix's design.
Our agents are separate, isolated invocations without that shared live process, so we make the
equivalent explicit instead of relying on it being implicit:

1. **Log in via `agent-browser`, launched through the Burp proxy.** Nothing routes the browser
   automatically — you must pass the flags yourself, every time:
   ```bash
   agent-browser --proxy http://127.0.0.1:8080 --ignore-https-errors --headed <command>
   ```
   That puts the login request/response, including `Set-Cookie` headers, into Burp's **Proxy
   history**, where any agent can pull it with `get_proxy_http_history_regex` and the operator can
   watch it live. `--ignore-https-errors` is what avoids needing Burp's CA in the browser's trust
   store. Omit the flags and the traffic goes straight out, captured nowhere — the browsing pass
   still "works", it just silently produces no reusable history.
2. **Also persist the session explicitly**, because not every agent will be driving
   `agent-browser` itself — most tester agents make direct `curl`/Python requests for speed, and
   those have no live browser to inherit cookies from:
   - `agent-browser state save state/browser_auth.json` — agent-browser's own native session
     persistence (cookies + localStorage in one file). Any later `agent-browser` invocation can
     start already-logged-in with `agent-browser --state state/browser_auth.json open <url>`.
   - Also write the plain-text companion `state/session.md` (template already in this repo) — the
     literal `Cookie:` header value, any bearer/auth headers, which account/role it is, and when
     it was captured — so a `curl`/Python-based agent can read it directly and drop it into its
     own requests without parsing the JSON state file.
3. **Refresh both when the session goes stale** (auth errors partway through an engagement) —
   don't let every subsequent agent independently rediscover and work around a dead session;
   whichever agent notices first re-authenticates and updates both files.

**If no test account exists yet and the target requires self-registration**, create one instead
of asking the user for pre-existing credentials:

1. Register through `agent-browser` (real signup form, same reasoning as login above — never a
   scripted raw POST).
2. Use a Gmail address you control for the signup email. If the target sends an OTP/verification
   code by email, retrieve it with `scripts/gmail_otp.py` (IMAP, read-only, credentials in
   `state/gmail_credentials.md` — gitignored, ask the user if that file is still empty/template):
   ```bash
   python3 scripts/gmail_otp.py --from <target-domain-or-sender> --wait 60
   ```
   It polls the inbox and prints matching emails (date/from/subject/body) — pull the actual code
   out of the body yourself, since every target formats/phrases it differently; the script
   deliberately doesn't guess a single regex for "the code."
3. Complete the verification step in the browser with the retrieved code, then proceed with the
   session-capture steps above (1-3) exactly as if this were a pre-existing account.

**If registration or login is gated by a CAPTCHA/bot-check (reCAPTCHA, hCaptcha, Cloudflare
Turnstile, "prove you're human," etc.) that blocks automated completion: stop. Do not attempt to
solve or bypass it** — that's not a coverage gap to route around, it's a hard line. Defeating a
site's anti-abuse/anti-automation protection is a different thing from testing the application
itself, and it's not something to build standing capability for regardless of target.

The actual solution needs exactly one human click, not zero:

1. Open the page with `agent-browser open --headed <url>` (or re-open the existing session in
   headed mode) — a real, visible Chrome window, not the invisible default.
2. Report this back as a **blocker**, not a routine coverage gap — the orchestrator needs to
   surface it to the user and wait, not just note it and move on: "Registration/login on `<url>`
   is gated by `<captcha type>`. A browser window is open at that page — please complete it
   manually, then confirm." Do not close the browser or attempt anything else on this target
   until you hear back.
3. Once the user confirms, capture the session exactly as in step 1-3 above
   (`agent-browser state save`, etc.) — it's the *same* browser session, so whatever the user just
   did (finished the CAPTCHA, submitted the form, verified the OTP) is already reflected in its
   cookies. Nothing needs to be redone.
4. Everything downstream is unaffected — every tester agent consumes the resulting session the
   same way whether a human or an agent completed that one step.

## Output Format for Leads

[Your own standard for how a "lead" (a specific endpoint+parameter worth a specialist's
attention) should be phrased so the orchestrator can build a concrete dispatch plan from it —
`recon-agent`'s own file already has a default shape for this; put your refinements here if you
want something different.]
