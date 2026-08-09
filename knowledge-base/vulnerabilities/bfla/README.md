---
name: bfla
description: Broken Function-Level Authorization / privilege escalation — access to functions/endpoints/actions beyond a user's role. Detection, exploitation, and validation.
---

# Broken Function-Level Authorization (BFLA) / Privilege Escalation

A user reaches a *function* (endpoint, action, admin capability) their role shouldn't allow —
distinct from [IDOR](../idor/README.md), which is about a specific *object*. In practice you test
both together across the app's role structure; this file owns the role-and-function side.

> **Seeded content.** Captured from a practitioner's methodology as a starting set — the role-pair
> strategy, the mental model, and the highest-value patterns, not an exhaustive catalog. Grow from
> other sources over time.

## Before testing: explore at the highest role, map the role matrix

1. **Be the highest role and explore the whole app *before* testing.** Functions and options only
   appear under certain conditions — uploading a PDF may expose 10 options, uploading a text file
   a different set. If you don't surface the hidden functions first, you never test them. Browsing
   thoroughly as owner/admin is what reveals the real function set.
2. **Build the role × permission matrix.** List the roles top to bottom (e.g. owner → admin →
   member) and, per function, who's allowed. This is recon output — `recon-agent` should hand the
   orchestrator this matrix (see `../../reconnaissance/attack_surface_mapping.md`).
3. **Watch the owner-vs-invited-admin nuance:** often the *owner* is an admin, but an *invited*
   admin doesn't get every owner-level capability — security/account-settings actions stay
   owner-only. Always diff the actual capabilities of two same-named roles, especially around
   account/org settings and anything security-related.

## The core strategy: test *adjacent* role pairs

Don't test every role against every other. Test each role against the one **directly below** it:
owner↔admin, then admin↔member, and so on down. Two reasons, and the second is the one people
miss:

1. **Coverage & organization** — it bounds the surface into a clean sequence.
2. **It catches a specific, common misconfiguration:** backends sometimes reject the *lowest* role
   but forget to check a *middle* role. If you only test lowest-vs-highest, you miss it. Adjacent
   pairs cover the middle. (In the source material this exact gap — admin denied, lower user
   denied, but a *different mid-tier role* allowed — recurred across multiple programs.)

**Don't redundantly re-test:** once you've tested an endpoint at the owner↔admin pair and the
higher role of the pair *couldn't* access it, the lower role almost never can either (empirically
~90%+), so skip re-testing that same endpoint downward. **But do** test, at each lower pair, the
endpoints the higher pair *didn't* cover (the ones that role legitimately can reach) — those are
new surface.

## Attack Surface

- Admin/settings functions reachable by a lower role (org settings, member management, billing,
  security).
- State-changing actions on shared resources — share, invite, move, rename, delete, **revoke a
  grant**, approve/deny an access request — where the action should require a higher role.
- Per-object role assignment (invite someone at a role) where a lower role can invite at, or act
  as, a higher one.
- GraphQL mutations gated by role — test each mutation individually with a lower-role session (see
  [`../../protocols/graphql/`](../../protocols/graphql/README.md)).

## Detection Techniques

For each function in the matrix, replay the request that performs it using the **lower** role's
session and see if it still succeeds. At scale this is the Autorize-equivalent replay-and-diff in
[`../../methodology/agent_tooling.md`](../../methodology/agent_tooling.md) — no Burp GUI needed.

Key value shapes to try per action (from the source material):
- **Revoke-grant privesc:** a mid role (e.g. "Pro") able to revoke *any* user's access grant on
  *any* document — an action that should be owner/manager-only.
- **Rename / move / share of a shared resource** by an attacker who was only given a low
  collaborator role — the backend authorizes the *folder access* but not the *action*.
- **Invite/assign at a higher role than yours**, or act on an object with a role you were never
  granted.

Mind the request shape: some functions only accept a specific `Content-Type` (e.g. a GraphQL-style
`application/json`-plus-suffix); a plain body gets a 401/403 that looks like enforcement but is
just a malformed request. Match the exact format before concluding a function is protected.

## Exploitation & Validation

- Prove it with the two authorized accounts at the two roles; show the lower role performed an
  action reserved for the higher one, and that the effect actually took (the rename/move/revoke
  persisted — re-fetch as the victim to confirm).
- Multi-parameter gap applies here too: if a direct action is denied, check whether the backend
  validated the resource id (which you may legitimately control) rather than your permission —
  see [IDOR § Multi-parameter validation gap](../idor/README.md).

## Severity escalation — before you report

Same ladder as IDOR: works against the role just below → baseline; a *lower* role → higher; from
**outside the org entirely** → higher still. Report at the highest demonstrated level. See
[`../../methodology/validation.md`](../../methodology/validation.md).

## False Positives

- The lower role was *supposed* to have the capability (re-check the matrix / intended model).
- A 401/403 that's actually a malformed request (wrong `Content-Type`/format), not real
  enforcement — fix the request shape and retry before calling it "protected."
- Replay-diff "BYPASSED" is a heuristic — confirm the action truly executed as the lower role.

## Impact

Privilege escalation up to full admin/owner capability, unauthorized state changes on other
users'/tenants' resources, and — chained with the cross-org pattern — tenant-wide compromise on
multi-tenant SaaS.

## Reporting Notes

State the two roles and accounts, the exact function/action, that the lower role performed it, and
the confirmed effect. Report at the highest demonstrated severity.

---

Supporting files: `wordlists/`, `payloads/`, `scripts/` (role-matrix replay harness).
`bfla-agent` reads this file first, then `../../methodology/agent_tooling.md`.
