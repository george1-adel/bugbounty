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
  every batch rather than discarding them.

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

[Your own additions — crawling depth/bounds, API-spec discovery, parameter mining with `arjun`
(see `../methodology/agent_tooling.md`).]

## Technology Fingerprinting

[Your own approach to identifying frameworks, libraries, versions, cloud provider signals.]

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

1. **Log in via `agent-browser`.** Its traffic is already routed through Caido automatically (no
   `--proxy` flag needed) — so the login request/response, including `Set-Cookie` headers, lands
   in Caido's shared capture exactly the way it would in Strix. Any agent with Caido tool access
   can see it there via Caido's request history without needing anything else.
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

[Your own refinements go here — e.g. how to detect session expiry proactively, whether to capture
multiple accounts/roles up front (useful for IDOR/BFLA testing later), MFA handling.]

## White-Box Additions (when source is available)

[Your own approach to mapping repository structure, entry points, routes/handlers, and
auth/authz logic from source.]

## Output Format for Leads

[Your own standard for how a "lead" (a specific endpoint+parameter worth a specialist's
attention) should be phrased so the orchestrator can build a concrete dispatch plan from it —
`recon-agent`'s own file already has a default shape for this; put your refinements here if you
want something different.]
