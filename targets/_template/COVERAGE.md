# <COMPANY> — Coverage Log / Index

> **Read this first, every session.** It is the map to everything in this workspace and the live
> state of the engagement. It is the orchestrator's only persistent memory across sessions —
> keep it current, or the next session re-does recon it already paid for.
>
> Maintained by the **orchestrator only**. Update it as you dispatch, and again as results come back.

## Status

- **Company:** <name>
- **Workspace:** `/home/OFFA/hunt/<company>/`
- **Program / platform:** <from `SCOPE.md`>
- **Scope type:** <single domain | wildcard | pre-defined list | pre-collected subdomains>
- **Main application(s):** <the app(s) with a real login and app-specific logic — `CLAUDE.md`
  requires these be worked **one at a time**, with a checkpoint between each>
- **Active focus:** <which application / which batch is being worked right now>
- **Last activity:** <what actually happened, e.g. "idor-agent on /api/v2/orders — no finding">
- **Last updated:** <YYYY-MM-DD>   **Engagement started:** <YYYY-MM-DD>

> **There is no "current phase."** Recon is never globally *done* — a new subdomain, a new JS
> bundle, a new API version, or an account you finally got all make it worth running again. What
> completes is a **run**: one agent, one selector, one date. `runs.tsv` is that record. Writing
> "recon done → testing pending" tells a future session that discovery is finished, which it
> never is.

## Rules of engagement — quick card

> `SCOPE.md` is the authority. This is the card you read before every dispatch.

- **Rate limit:** <from `SCOPE.md`>
- **Required header:** <or none>
- **Accounts:** <self-register allowed | provided | none> — **none blocks `idor-agent`/`bfla-agent`
  entirely**, they need two identities
- **Heavy work:** VPS only (`state/vps.md`, `knowledge-base/methodology/agent_tooling.md`). The
  local link is metered — anything past a few dozen requests must not run on it.
- **Standing decisions in force:** <count — read them in `SCOPE.md`>

## Execution environment

> Machine-level connection and credentials live in the **repo**, gitignored, not here — this
> workspace is engagement data and must stay free of machine-specific detail so it can be archived
> or handed over.

| what | where | present? |
|---|---|---|
| VPS connection (host + key) | `/home/OFFA/bugbounty/state/vps.md` | <yes/no> |
| Gmail App Password (OTP retrieval) | `/home/OFFA/bugbounty/state/gmail_credentials.md` | <yes/no> |
| GitHub tokens (`github-dork-agent`) | `/home/OFFA/bugbounty/state/github_tokens.env` | <yes/no> |
| VirusTotal key (`virustotal-exposure-agent`) | `/home/OFFA/bugbounty/state/virustotal.env` | <yes/no> |
| Google CSE key (`dorks-agent`, optional) | `/home/OFFA/bugbounty/state/google_cse.md` | <yes/no> |
| `agent-browser` installed | `command -v agent-browser` | <yes/no> |

- **VPS working dir:** `~/hunt/<company>/` — raw output stays there; pull only what you analyze
  into `raw/`.
- **Live sessions:** `state/session.md` (gitignored) — every dispatched task that needs auth points
  at it rather than logging in again.

## Where everything lives

| you want | read |
|---|---|
| what may be touched | `SCOPE.md` |
| what the target *is* — architecture, patterns, lessons | `target.md` |
| the endpoint inventory, by function | `state/attack-surface/endpoints.md` |
| the ranked dispatch plan | `attack-surface.md` |
| what to test next, and why it is plausible | `hypotheses.md` |
| whether a probe was already sent | `tested.md` |
| which agent runs were bounded how | `runs.tsv` |
| every discrete fact and its evidence | `observations.tsv` |
| which accounts exist and work | `accounts.md` |
| what has been filed | `reports/INDEX.md` |

This file holds **decisions and state**, not counts. Do not mirror a table that already exists
somewhere else — a regenerated copy goes stale while still reading as current.

## Attack surface snapshot

- **Assets in scope:** <n>   **Live / reachable:** <n>   **Unreachable (and why):** <n>
- **Main applications:** <list>
- **Technologies fingerprinted:** <list — each one with a `knowledge-base/technologies/<tech>/`
  folder is a `technology-agent` dispatch>
- **Endpoints inventoried:** <n>   **API surfaces:** <REST / GraphQL / SOAP — base paths>

## Batch pool — large scopes only

> `CLAUDE.md` → "Large targets": the master pool lives with the **orchestrator only**. A tester is
> never handed the pool or told it exists; it only ever sees its 100-host batch.

- **Pool remaining:** <n>   **Batches worked:** <n>
- **Current batch:** `state/recon/batch_NN.txt` — <n> hosts (<~70 prioritized 200-OK / ~30 non-200>)

## Dispatch log

> One row per dispatch. This is what stops two agents being sent at the same surface, and what
> lets a session days later resume instead of re-testing.

| date | vuln class / purpose | surface | agent | status | notes |
|------|---------------------|---------|-------|--------|-------|
| | | | | | |

**Status meanings:**

- **pending** — planned at a checkpoint, not yet dispatched
- **testing** — agent dispatched, awaiting result
- **no-finding** — completed, nothing found
- **candidate** — tester reported a candidate, awaiting `validator-agent`
- **validating** — `validator-agent` dispatched
- **reported** — confirmed and filed by `reporter-agent` (see `reports/INDEX.md`)
- **refuted** — validator determined it was a false positive
- **blocker** — needs the user's action before it can continue (see below)

## Blockers — needs the user

> Distinct from a coverage gap: work cannot continue until a human acts. The one that comes up in
> practice is a CAPTCHA or bot-check on registration/login — never instruct any agent to solve or
> bypass one. Relay the exact URL, note that a headed browser is open and waiting, and stop.

- <what is blocked · exact URL · what the user needs to do · since when>

## Open leads

> Things worth a dispatch that have not had one yet, or that stalled on a precondition. Each one
> says what would unblock it — a lead without that is a note, not a lead.

- <lead · why it matters · what it is waiting on>

## Open threads / next actions

- <what to consider running next — sequencing preferences from the user land here, not in `SCOPE.md`>

## Session history

> One short block per session, appended. Enough that a session a week later knows what was decided
> and why, without re-reading the whole log.

### <YYYY-MM-DD>

- <what was worked, what was decided, what was left open>
