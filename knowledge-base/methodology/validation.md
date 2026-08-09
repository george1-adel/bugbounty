---
name: validation
description: Cross-cutting standard for how validator-agent confirms/refutes a candidate finding and how all agents assess real impact vs. theoretical risk
---

# Validation Standards

`validator-agent` reads this file for every finding it validates, in addition to the specific
vulnerability class's own README. This file holds the standard that applies *across* classes;
class-specific false-positive patterns belong in each class's own `README.md`.

## What Counts as Proof

[Your own standard for what separates "confirmed" from "plausible" — e.g. what evidence is always
required regardless of vulnerability class, what's never sufficient on its own.]

## Assessing Real Impact vs. Theoretical Risk

[Your own approach to scoring what was *actually demonstrated* rather than the theoretical
ceiling of the vulnerability class — e.g. how you treat reachability-without-exploitation,
scanner labels, public/intended-to-be-public data, demo/sandbox environments.]

**Severity escalation ladder (seeded — access-control findings).** For an access-control finding,
don't settle on the first level that works; climb before concluding, and score at the *highest*
level actually demonstrated:
1. Works against the role just below the resource owner → baseline.
2. Works against a *lower* role → higher.
3. Works, and the request carries an id, **from an account entirely outside the org/tenant** →
   higher still; with sensitive data (PII, financial, credentials) this reaches P1/Critical.
The validator's job includes checking whether the tester *under-escalated* — a confirmed but
under-scored finding should be flagged for re-escalation, not just rubber-stamped at the tester's
level.

## Common Cross-Class False-Positive Patterns

[Patterns that trip up validation regardless of vulnerability class — e.g. shared caches/proxies,
WAF/CDN error pages, environment-specific quirks. Class-specific ones belong in each class's own
README instead.]

**Replay-diff heuristic is not proof (seeded).** The Autorize-equivalent replay-and-diff approach
(`agent_tooling.md`) flags "BYPASSED" on a status+length match — a *heuristic*, not confirmation.
Before confirming any access-control finding sourced from it:
- Verify the returned data is genuinely the *victim's* and genuinely sensitive, not a shared
  template, public data, or a generic 200.
- A 200 with a *different* length isn't automatically "enforced" — it can be the object returned
  with some fields filtered; read it.
- An endpoint that returns the *attacker's own* data on a session swap (no id in the request) is
  correct behavior, not IDOR.
- A 401/403 can be a *malformed request* (wrong `Content-Type`/format), not real enforcement —
  re-send with the exact expected shape before trusting an "enforced" verdict.

## When to Return INCONCLUSIVE

[Your own bar for when a finding should be sent back as inconclusive rather than forced into
CONFIRMED or REFUTED.]
