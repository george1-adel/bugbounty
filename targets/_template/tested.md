# <COMPANY> — Tested Log

> **One row per probe actually sent.** Written by the orchestrator from what testers report back —
> a tester's return *is* its report (`CLAUDE.md`), and this is where that report stops being
> ephemeral.
>
> Two jobs, and they are not the same job:
> 1. **Never re-test the same thing.** Across sessions, across agents, across weeks.
> 2. **Group confirmed findings by `fix_locus`** — the distinct code/config location a fix would
>    touch. Two bugs with one fix locus are usually one report; the program pays them as one
>    anyway (systemic-issue decay), so filing them separately costs you nothing and gains nothing.

**`fix_locus` is the dedup key for findings, not for coverage.** Before a bug is confirmed, the
real fix locus is still a hypothesis — so do not use it to decide what has been covered.

## The cell

A cell is **`entrypoint × class × principal × variant`**. All four, or the row claims more than it
proved.

- `class` — from the roster in `.claude/agents/`
- `principal` — which account or `unauth` the probe ran as (labels from `accounts.md`)
- `variant` — see below
- `run_id` — the bounded run this belonged to (`runs.tsv`), so a probe traces back to the selector,
  sources, and limitations it was taken under

`result` = `not-vuln` | `vuln` | `inconclusive` | `out-of-scope` | `not-applicable`

`coverage` = `tested` | `partial` | `blocked` | `deferred`
— **`blocked` is not `not-vuln`.** A cell you could not reach and a cell you resolved are different
answers, and collapsing them is how a surface gets marked clean without being tested.

## `variant` is what keeps this honest

Without it, one row claims a whole class on an entrypoint. `sqli` on `POST /search` tested against
`q` says nothing about:

- `filters[name]` in the JSON body reaching a different query builder
- an XML body reaching a different parser
- the older `/v1/search` handler still mounted
- a GraphQL resolver sharing the route

Name the input location, the parser, the handler version, or the technique.

For **authorization**, the variant is the *relationship*, not the account: `user-b reads user-a's
object` does not resolve `user-a reads user-b's`, cross-tenant, same-tenant-other-member,
former-member, or share-recipient-reads-parent. **Each is its own row.**

## A resolved negative must be evidenced

`result = not-vuln` is the strongest claim in this file — it removes work from the list, for every
future session. It needs both a `method` (what was actually sent) and an `artifact_ptr` (where the
evidence is). Without both, write `partial`.

An unevidenced negative is an assertion, and a later session cannot tell the two apart. This
matters most for the negatives that *feel* obvious: "the login is fine" with nothing behind it is
how a real bug survives an engagement.

`artifact_ptr` → `investigations/<lead>/<file>` or `raw/<file>`. A pointer to nothing is not a
pointer.

## The log

| date | run_id | entrypoint | variant | class | principal | method | result | coverage | fix_locus | artifact_ptr |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |

## Negative results worth remembering

> The ones where you understand *why* it is not vulnerable. That reasoning usually generalises to
> other endpoints on the same stack — which is worth far more than the single row above.
> Promote the generalisation to `target.md` → "What testing taught us".

- <"tried X on Y, solidly not vulnerable because Z — which also rules out A and B">

## Refuted candidates

> A tester reported it, `validator-agent` knocked it down. Record it here rather than deleting the
> row: the same shape will look promising again in three weeks, and it stops the same candidate
> being re-filed.

| date | candidate | reported by | why it was refuted |
|---|---|---|---|
| | | | |

## Reopened

> A resolved cell stops being true when the surface moves — a deploy, a new API version, an auth
> redesign, a new parameter. **Add a fresh row rather than editing the old one:** the history is
> itself evidence about the target, and two conflicting rows are informative in a way that a
> silently-overwritten one is not.

- <date · cell · why it was reopened>

## Blocked cells — what would unblock them

> Every `coverage = blocked` row, with the one thing that would resolve it. This is the list the
> orchestrator reads when a new account, a new session, or a new vantage point becomes available.

| cell | blocked on | would be unblocked by |
|---|---|---|
| | | |
