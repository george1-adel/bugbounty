---
status: active
---

# <COMPANY> — Scope

> **This file gates execution.** `CLAUDE.md` → Step 0: an asset that is not listed below is not
> touched, and no sub-agent is dispatched against it. It is not background context to reason
> around — it is what makes this testing legal and program-compliant.
>
> Scope changes are a deliberate edit made here on the user's explicit instruction. Never inferred
> from a passing mention in chat, and never widened by a sub-agent. If an asset is not
> unambiguously covered, record the ambiguity below and **ask** — do not silently decide either way.
>
> Read this at the start of every session, before anything else.

## Program

- **Name:** <program name>
- **Platform:** <HackerOne / YesWeHack / Bugcrowd / Intigriti / private>
- **Program page:** <URL or "none supplied">
- **Focus** (what the program says it cares about): <e.g. e-commerce, CIAM, connected services>
- **Program freshness:** <fresh (just launched) | established> — drives dispatch ordering
  (`CLAUDE.md` → Access-control dispatch strategy: fresh ⇒ high-impact destructive actions first,
  outside-in; established ⇒ deeper, inside-out, for what others missed)

### Reward grid

<!-- the program's own payout table — it is how you prioritise, not a formality -->

| asset value | Low | Medium | High | Critical |
|---|---|---|---|---|
| | | | | |

- **Flat / special payouts:** <e.g. subdomain takeover €200>
- **Decay on systemic issues:** <e.g. 2nd 100%, 3rd 75%, 4th 50%…>

## Scope type

- [ ] **Single domain** — exactly one host, nothing else → `recon-agent` directly
- [ ] **Wildcard / open scope** → `subdomain-enum-agent` **first**, then `recon-agent` on its list
- [ ] **Pre-defined enumerated list** — only the assets below, **not** a wildcard, no enumeration
- [ ] **Pre-collected subdomains** — user supplied a file/directory → `recon-agent` directly on it
- [ ] **Other** — <describe>

**Asset list source:** <file path, program page, or "listed inline below">

## Supplied scope statement — verbatim

> Copied exactly as the user or the program page stated it. Do **not** expand a company name into
> domains here, and do not reinterpret a wildcard. Interpretation happens in the allowlist below,
> where it is visible as interpretation.

```text
TBD — blocking: no authorization boundary has been supplied
```

## Supplied exclusions — verbatim

```text
exclusions: none stated
```

`exclusions: none stated` is not `exclusions: none`. Ask before touching a surprising asset.

## Authorized targets

> The operative list. One row per asset. `value` drives the reward grid and therefore the order
> specialists get dispatched in.

| asset | type | asset value | notes / known constraints |
|---|---|---|---|
| | | | |

**Everything not on this list is out of scope.**

### Explicitly out of scope

<!-- one host or subtree per line. An exclusion is a host or a subtree, never an apex that would
     cancel an inclusion. -->

- <none stated>

> Exclusions that are not domain-shaped — "divested brands", "third-party SaaS", "anything behind
> the partner login" — cannot be matched mechanically. Write them here as prose anyway, and treat
> them as blocking: if a task would touch one, stop and ask.

### Unresolved — do not touch

> Assets where sources conflicted, or where the statement is ambiguous, each with the specific
> question that would settle it. An omitted asset looks examined; an unresolved one is honest.

- <asset · what is ambiguous · what would settle it>

## Non-qualifying — do not report

> The program's own exclusion list, verbatim where supplied. These are not "low severity" — they
> are **not reportable**, so a tester that finds one has found nothing. Worth reading before
> Checkpoint 1, because it removes whole dispatches from the plan.

- <e.g. self-XSS · missing security headers without PoC · rate limiting · user enumeration ·
  SPF/DKIM/DMARC · clickjacking · DoS · CVEs without exploitable PoC · info disclosure without PoC>

## Rules of engagement — HARD limits

> Verbatim where the program supplied them. Every one of these binds every dispatched sub-agent,
> and the orchestrator is the first line of enforcement — do not hand a tester a task that goes
> near a boundary.

- **Rate limit:** <max req/s the program allows — overrides our defaults when stricter>
- **Required attribution header:** <e.g. `X-Bug-Bounty: <handle>` | none>
- **No DoS.** No test that could degrade or interrupt service.
- **No automated scanners / high-traffic tooling** <if the program says so> — targeted, low-volume,
  manual-style probing only.
- **Do not leak, manipulate, or destroy user data.** Access only the minimum needed to prove a
  vulnerability. For IDOR/BOLA use two **self-owned** accounts; never pull a real third party's data.
- **No CAPTCHA / bot-check bypass.** If registration or login is gated, STOP and hand the one human
  click back to the user (headed-browser handoff, `CLAUDE.md` → "Handling a reported blocker").
- **Forms / contact / reservation features:** <required alias, e.g. `*@wearehackerone.com` /
  `*@yeswehack.ninja`> and append to free-text fields: `<the program's required marker>`
- **No vulnerability disclosure** (full, partial, or otherwise).
- **Testing window:** <if the program defines one>
- **PoC requirement:** <e.g. "proof of exploitation showing final impact is required for reward">
- **Country / locale variants:** <e.g. file one report and note cross-variant applicability —
  per-country duplicates are not rewarded>
- If unsure whether a probe is in-bounds → **STOP and escalate to the user.**

## Standing decisions — the user said so, and it holds across sessions

> **These live here because this file loads every session.** A constraint recorded somewhere the
> next session does not read is a constraint that gets violated.
>
> **Append-only.** When a decision is reversed, mark it superseded with the date rather than
> deleting it — a decision that was true for three weeks explains three weeks of findings.

| date | decision | why | supersedes |
|---|---|---|---|
<!-- example row (not data):
| <YYYY-MM-DD> | <do not test payment actions — read-only on /billing/*> | <user's reason> | — |
-->

Two kinds live here and they are **not** the same:

- **Constraints** — *"no new accounts without confirmation"*, *"read-only on billing"*. These bind
  every later session. If a task would cross one, say so and ask.
- **Interpretations** — *"treat `acme.com` as one host, not an apex"*. These resolve an ambiguity
  once. **Never silently re-interpret one in a later session** — if it looks wrong, say so and ask.

Sequencing preferences (*"do the API before the storefront"*) are **not** decisions — they are next
actions, and they belong in `COVERAGE.md` under Open threads.

## Testing mode

- [ ] Black-box (URL/domain only)
- [ ] White-box (source available → `reporter-agent` writes an inline fix)
- [ ] Combined

## Known constraints on reachability

> Not scope — **capability**. An asset can be authorized and still be untestable from here (edge
> 403 by IP reputation or geo, a WAF that blocks the login POST, a required VPN). Record it once,
> so a later session does not spend a dispatch rediscovering it.

- <asset(s) · what is observed · what would change it>

## Source

- **Supplied by:** <user / program page / private brief>
- **Recorded:** <YYYY-MM-DD>
- **Evidence:** `scope-evidence.md`

## History

> Engagement switches, scope expansions, and asset additions — each with its date and who asked.

- <YYYY-MM-DD · what changed · on whose instruction>
