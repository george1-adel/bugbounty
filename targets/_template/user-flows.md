# <COMPANY> — User flows

> The journeys a **user of the target application** actually takes. Written by `recon-agent` during
> application mapping, and it is what makes business-logic testing possible — a feature list is not.
>
> A flow earns a row when it **changes state** or **touches an object someone else owns**.
> Read-only navigation is not a flow.

| name | steps | principals | objects | state changes |
|---|---|---|---|---|
<!-- example row (not data):
| <checkout> | <1 add to cart · 2 apply coupon · 3 pay · 4 confirm> | <user-a> | <cart, coupon, order, payment> | <order created, stock decremented, coupon consumed> |
-->

## Where the logic bugs live

Read each flow above against these four questions — they are what `business-logic-agent`,
`race-condition-agent`, and the access-control agents are dispatched on:

- **Steps that can be skipped or reordered** — does step 3 verify step 2 actually happened, or does
  it trust that the client got there in order?
- **Objects named by one principal, acted on by another** — the authorization question. Every one
  of these is an `idor-agent` / `bfla-agent` row in `attack-surface.md`.
- **State changes that are not idempotent** — replay, double-spend, and the concurrency window.
  These are `race-condition-agent` (`knowledge-base/vulnerabilities/race_condition/`).
- **Guards that decline to run rather than failing closed** — a check skipped when a field is
  absent, a validation that only fires on the happy path, an authorization that runs on the list
  endpoint but not the detail one.

## Value-bearing steps

> Where money, credit, entitlement, or quota changes hands. These are worth more than the rest of
> the map combined, because impact here is **observable** — a balance moved, an order created, a
> plan upgraded — rather than inferred.

| flow | step | what has value | who is allowed to move it |
|---|---|---|---|
| | | | |

## Cross-principal flows

> Anything where one user's action lands in another user's context — invites, shares, transfers,
> team membership, delegated access, exports mailed elsewhere. These carry both the authorization
> bugs and the stored-XSS/injection sinks that reach a *different* user, which is what makes them
> reportable rather than self-inflicted.

| flow | initiator | lands on | what crosses |
|---|---|---|---|
| | | | |

Each row that survives scrutiny becomes a `hypotheses.md` entry with a class from
`.claude/agents/` — usually `business-logic`, `race-condition`, `idor`, or `bfla`.
