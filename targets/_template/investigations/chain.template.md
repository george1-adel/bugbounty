# Chain — <lead>

> Copy this into `investigations/<lead-slug>/chain.md` when impact crosses **more than one
> entrypoint or vulnerability class**. Individual probes still get their rows in `tested.md`;
> this file preserves how the primitives **compose**, which no single row can show.
>
> Chains are where the value is on an established program: each link on its own is often
> low-severity or already reported, and the composition is neither.

## Goal and boundary

- **Intended impact:** <the concrete attacker outcome, in one sentence>
- **Scope basis:** <the exact clause in `SCOPE.md` that authorizes every host in the chain — if any
  link touches an unlisted asset, the chain stops there>
- **User-approved ceiling:** <what may actually be demonstrated, and what must remain hypothetical>

## Chain graph

| step | entrypoint | class / primitive | principal | precondition | oracle | status | artifact_ptr |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | hypothesis | |
| 2 | | | | | | hypothesis | |

- **precondition** — what must already be true for this step to work. A chain is only as strong as
  its least-established precondition.
- **oracle** — how you *observe* the step succeeded. A step with no oracle is a step you are
  assuming, and it is where chains quietly become fiction.
- **status** — `hypothesis` | `demonstrated` | `refuted` | `blocked (approval)` |
  `blocked (precondition)`

## Approval gates

> Some links must not be executed without asking, even in scope: anything that reads across a
> tenant boundary, escalates privilege, changes state that is not trivially reversible, or replays
> broadly. Ask before, not after.

| before action | why approval is needed | status |
|---|---|---|
<!-- example row (not data):
| <cross-tenant read of user-c's object> | <touches a second org's data; RoE limits to minimum needed> | pending |
-->

## Impact argument

- **FACT — what the stored artifacts actually prove:** <>
- **HYPOTHESIS — what the next safe link would establish:** <>
- **Gap:** <what stands between the two, and whether it can be closed within the rules of engagement>

> This section is the whole point. The user's standard is that **impact must be demonstrated, not
> inferred** — so a chain that ends in "and from here an attacker could presumably…" is not
> finished, and should not be handed to `reporter-agent`. Say plainly which link is unproven.

## Dead ends and alternatives

> Failed links, the discriminator that killed each, and what materially new evidence would reopen
> it. This is what stops the next session re-walking the same branch.

- <failed link · what ruled it out · what would reopen it>

## Fix locus

- <the distinct code/config location(s) a fix would touch — if all links share one, this is one
  report, not N>
