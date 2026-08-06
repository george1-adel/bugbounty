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

## Common Cross-Class False-Positive Patterns

[Patterns that trip up validation regardless of vulnerability class — e.g. shared caches/proxies,
WAF/CDN error pages, environment-specific quirks. Class-specific ones belong in each class's own
README instead.]

## When to Return INCONCLUSIVE

[Your own bar for when a finding should be sent back as inconclusive rather than forced into
CONFIRMED or REFUTED.]
