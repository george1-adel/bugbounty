---
name: business_logic
description: Business logic flaw detection, exploitation, and validation — abuse of intended application workflow rather than a technical control
---

# Business Logic Flaws

Abusing the application's *intended* workflow — payment/plan gating, quotas, quantity/limit
enforcement, multi-step state transitions — rather than breaking a technical control. The bug is
that the logic can be driven into a state the designers didn't anticipate.

> **Seeded content.** A few concrete, reproducible patterns captured from a practitioner's
> methodology as a starting set — not exhaustive. Grow from other sources over time. **Honesty
> note:** the specific reports behind these were closed by their programs as *duplicate* or *informative*
> (the hunter argued some should have scored higher). The *techniques* are sound and reproducible;
> that they didn't always pay out is itself useful signal — expect friction convincing triagers of
> business-logic impact (a recurring theme, and a reason this hunter leaned more on
> access-control/recon findings, which triage more cleanly).

## Attack Surface

- **Payment / plan-upgrade flows** — anywhere a paid capability is gated, and the payment step and
  the entitlement step are separate requests.
- **Quota / limit enforcement** — invite limits, seat counts, rate/usage caps, especially where
  the *limit* is enforced on a different quantity than it's advertised on.
- **Multi-step workflows with a check-then-act window** — invite → activate, request → approve,
  reserve → confirm — where concurrency (race conditions) can slip an extra unit through.

## Detection Techniques — concrete patterns

**1. Payment-token drop (free plan upgrade).** When upgrading a plan, the flow often: (a) posts
card data to a payment gateway (Stripe/PaymentGW), (b) gets a token back, (c) the *app's own*
endpoint takes `token + plan_name` (+ maybe an id) to apply the upgrade. Try **removing the token
entirely** and sending the entitlement request without it. If the app applies the upgrade anyway,
you've upgraded to the top plan for free. (Source material: this worked, upgrading to the highest
plan — a real recurring-revenue loss; closed as duplicate/informative.)

**2. Quota enforced on the wrong quantity.** A plan allows inviting only N *active* users. But if
the limit is checked against *active* users rather than *total invitations*, invite far more than
N, keep only N active, and the rest sit dormant. Then flip them: **deactivate** invited users to
free active slots, invite more, and **race-condition-reactivate** all of them at once (see
`../../methodology/agent_tooling.md` for the agent-executable race approach —
`caido_race_window_send` or concurrent `httpx`) to exceed the paid active-user cap without paying.
(Source material: both the simple version — "limit is on invitations, enforced on active users" —
and the race-reactivation version; closed as "not expected behavior" / duplicate.)

**3. Check-then-act races generally.** Any "you may do this K times" limit is a candidate: fire
the limited action many times concurrently so the check passes before the counter increments.
Confirm with multiple successful outcomes across repeated runs, not one lucky hit.

## Exploitation & Validation

- Prove the *effect*, not just a 200: the plan actually shows upgraded, the active-user count
  actually exceeds the cap, the extra unit actually persists. Re-fetch state to confirm.
- Do the money/quota manipulation only on your own authorized test accounts, and keep volume
  modest — you're demonstrating the flaw, not farming resources.
- For races, demonstrate reproducibility; a single anomalous success isn't proof.

## False Positives

- "Not expected behavior" that the program considers intended/acceptable — business-logic impact
  is a judgment call the triager makes; frame impact concretely (dollar loss, cap bypassed) and
  expect pushback.
- A 200 that doesn't actually change billable state on re-fetch.
- A race that "worked once" but isn't reproducible (timing noise).

## Impact

Revenue loss (free upgrades, quota/seat bypass), resource abuse, and workflow subversion. Severity
hinges on demonstrated concrete impact, which for this class is exactly where triage friction is
highest — make the impact undeniable.

## Reporting Notes

Lead with the concrete, quantified impact (dollars/seats/units). Show the before/after billable
state, the exact request sequence (including the race timing where relevant), and that the effect
persisted. Score on demonstrated impact, and expect to have to defend it — the source material's
recurring lesson is that this class is harder to get credited than access-control/recon findings.

---

Supporting files: `wordlists/`, `payloads/`, `scripts/` (race harnesses — see
`../../methodology/agent_tooling.md`). `business-logic-agent` reads this file first, then
`../../methodology/agent_tooling.md`.
