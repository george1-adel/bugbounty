# <COMPANY> — Hypotheses (testing backlog)

> Testable ideas, ranked. Generated from `attack-surface.md`, `user-flows.md`, `target.md`, and
> your own analysis. Each stays a **HYPOTHESIS** until `validator-agent` says otherwise.
>
> The user picks which to test at Checkpoint 1. Testers get **one scoped task each** —
> a hypothesis is what a task string is written from.

## What makes a row worth having

A hypothesis names a **mechanism**, not a wish. *"Maybe there's IDOR somewhere in the API"* is not
testable and cannot be dispatched. *"`GET /api/v2/invoices/{id}` takes a sequential integer and the
list endpoint leaks other tenants' ids in `related_ids` — so the object reference is guessable and
the guard may be list-only"* is a task.

**Bias toward business-logic, chained, and deep-understanding bugs over scanner-class ones.**
On any program with history, the scanner-class surface is taken. What is left needs an account, a
second identity, a sequence, or an understanding of what the business actually does.

`status` = open | testing | confirmed | rejected · `id` = H-001, H-002, …

| id | target (url / function) | vuln_class | principals | rationale — why plausible, be specific | status | evidence_ptr |
|---|---|---|---|---|---|---|
| | | | | | | |

`vuln_class` comes from the roster in `.claude/agents/` — it is what decides which specialist gets
dispatched. `evidence_ptr` → `investigations/<lead>/` once work starts.

## Rejected — and what that taught

> A rejected hypothesis is not a dead row. **Why** it failed usually narrows or widens a whole
> family of other candidates; that generalisation belongs in `target.md` → "What testing taught us".

| id | why it was rejected | what it ruled out beyond itself |
|---|---|---|
| | | |

## Blocked on a precondition

> Hypotheses that are plausible and cannot be tested yet — a missing account, an unreachable host,
> a token only a real device issues. These are the first thing to re-read when a blocker clears.

| id | blocked on | would be unblocked by |
|---|---|---|
| | | |

## Parking lot

> Half-formed ideas, not yet sharp enough to be a row. Kept because the shape often becomes
> testable once recon fills in one more fact.

- <>
