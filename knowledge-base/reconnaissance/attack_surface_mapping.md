---
name: attack_surface_mapping
description: Attack surface mapping methodology used by recon-agent before any vulnerability testing begins
---

# Attack Surface Mapping

`recon-agent` reads this file first, for every engagement. This is where your own recon
methodology goes — the structure below is a starting point, replace/extend the bracketed
sections with your own approach and preferred tools.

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

[Your own refinements go here as we continue — e.g. what counts as a distinct "function" on a
given target, how deep/bounded the crawl should be, which crawler(s) to prefer.]

## Endpoint & Parameter Discovery

[Your own approach to crawling, JS analysis, API spec discovery, parameter mining.]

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
