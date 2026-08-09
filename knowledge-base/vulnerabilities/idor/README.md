---
name: idor
description: Insecure Direct Object Reference / broken object-level authorization — detection, exploitation, and validation
---

# IDOR (Insecure Direct Object Reference / Broken Object-Level Authorization)

The application uses a client-supplied identifier to fetch an object but doesn't verify the
requester is authorized to access *that specific object* — only that they're authenticated, or
that they hold *a* role, without checking the object actually belongs to them / their tenant.

> **Seeded content.** The techniques below were captured from a practitioner's methodology as a
> starting set — the mental model and the highest-value patterns, not an exhaustive catalog. Grow
> it from other sources over time. Companion function-level content lives in
> [`../bfla/README.md`](../bfla/README.md); the two are tested together in practice.

## The core mental model: what does the backend validate *on*?

Before crafting anything, ask one question of every ID-bearing request: **what is the backend
actually checking?** You're reasoning about the *structure* of the authorization logic, not the
source. The productive failure modes:

- It checks **"is the requester an admin?"** but not **"an admin *of the org that owns this
  object*?"** → an admin (or owner) of a *different* organization can access the object. This is
  the single highest-yield pattern below.
- It validates the **session identity** but the endpoint takes a **separate id parameter** that
  overrides it (e.g. `/api/users/{id}` returns whoever's id you pass, while the cookie is only
  used for "are you logged in").
- The request carries **two identifiers** and it validates the wrong one (see Multi-parameter gap).

Infer what's validated from the request itself: which of the auth header / cookie / body id does
flipping each one actually change the response? That tells you where the check is — and isn't.

## Attack Surface

- Any endpoint taking an object id: `/api/orders/{id}`, `?doc=123`, `node_id`/`folder_id` in a
  body, GraphQL `node(id:)` and id-bearing query arguments (see [`../../protocols/graphql/`](../../protocols/graphql/README.md)).
- Multi-tenant apps: anything scoped to an org/workspace/tenant — the cross-org pattern above.
- Endpoints reached through a shared-resource action (share, invite, move, rename, shortcut) where
  the object id travels in the request.
- Ids that appear **in responses** — one endpoint leaks an id (member id, connection id, node id)
  that is the missing input for an IDOR on a *different* endpoint. Always note ids a response
  hands you.

**Not IDOR-testable this way:** an endpoint that returns *your* data purely from your session with
**no id in the request** (e.g. `/me`) — swapping sessions just returns the attacker's own data.
The replay-and-diff approach only finds bugs where an id or shared reference is present.

## Detection Techniques

**Identifier manipulation — even when ids look unguessable:**
- Sequential numeric ids are trivially enumerable, but the vulnerability is the *missing check*,
  not the guessability — prove it by accessing another account's object, not by noting ids
  increment.
- Even when ids are **large random values or UUIDs**, still try replacing them with small
  sequential integers (`1, 2, 3 …`) — some backends accept both forms.
- **Don't stop at 1/2/3 returning "not found."** Ids often start high (e.g. the first ticket is
  `1000`, not `1`). Sweep a wide/large range before concluding an endpoint isn't enumerable. (A
  real support-ticket IDOR in the source material only surfaced around id ~53 of a *large* random
  space, and again only after climbing past the low numbers on a sequential endpoint.)

**Cross-account / cross-org:** with two authorized test accounts (ideally in two different orgs —
the `+attacker` / `+victim` accounts from `state/session.md`), take an object id belonging to A
and request it as B. Then, specifically, as an **admin/owner of a different org** — that's the
pattern the same-org test misses.

**Replay-and-diff at scale:** to test many endpoints at once, use the Autorize-equivalent
replay-and-diff script in [`../../methodology/agent_tooling.md`](../../methodology/agent_tooling.md)
— capture the victim's requests during recon, replay each with the attacker's session, flag the
ones that come back with the victim's data. This is how you cover a 200-endpoint app instead of
hand-checking each in a GUI.

## Exploitation & Validation

- Use only the authorized test accounts. Prove the boundary is crossed with *your* accounts —
  never read a real third party's data.
- Test read **and** write/update/delete/move/rename/share on the same object — write-path BOLA is
  usually higher severity than read.
- **Multi-parameter validation gap:** when a request carries two identifiers (e.g. a `folder_id`
  you *can* access plus content/object you supply), and a direct attempt is denied, check *which*
  id the backend validated. Put *your own* accessible id in the validated slot and the target in
  the other — a "create document" you're not allowed to do may succeed if the backend only checks
  the `folder_id` and you point it at *your* folder. Always know how many parameters the request
  carries and that you legitimately control at least one of them.
- A `200` with a *different* length than the victim's response isn't automatically "not
  vulnerable" — it can mean the object was returned with *some* fields filtered. Read it.

## Severity escalation — before you report

Don't file at the first working level. Climb:
1. Works against the role just below the owner → baseline.
2. Works against a *lower* role → higher.
3. Works, and the request takes an id, **from an account entirely outside the org** → higher
   still; with sensitive data (PII, financial, credentials) this can be P1/Critical.
Report at the **highest severity you can actually demonstrate**, not the first one you hit. (See
[`../../methodology/validation.md`](../../methodology/validation.md) and
[`../../methodology/reporting.md`](../../methodology/reporting.md).)

## False Positives

- Reachability ≠ IDOR: an endpoint returning your *own* data on a session swap is correct.
- Intentionally-public/shared objects (link-shared docs, public listings) accessed "cross-account"
  are by design — check the feature's intended access model first.
- Two test accounts that are actually in the same org/tenant by design.
- A replay-diff "BYPASSED" is a *heuristic* (status + length) — confirm the data is the victim's
  and sensitive, not a shared template or a generic 200.

## Impact

Unauthorized read/modify/delete of other users'/tenants' data (PII, financial, documents, private
messages); account takeover when the exposed object carries credentials/tokens/reset material.
Cross-org object access on multi-tenant SaaS is typically high/critical.

## Reporting Notes

State the exact two authorized accounts (and their orgs), the exact id swapped, the exact data or
action exposed, whether read or write, and horizontal vs. vertical vs. cross-org. Report at the
highest demonstrated severity per the escalation ladder above.

---

Supporting files: `wordlists/` (id-parameter names for mining — see `arjun` per
`../../methodology/agent_tooling.md`), `payloads/`, `scripts/` (e.g. the replay-diff harness).
`idor-agent` reads this file first, then `../../methodology/agent_tooling.md`.
