---
name: idor
description: Insecure Direct Object Reference / broken object-level authorization — detection, exploitation, and validation
---

# IDOR (Insecure Direct Object Reference / Broken Object-Level Authorization)

[Plain-language definition — replace with your own. This file is a structural example only:
it shows how a knowledge-base directory should be organized and documented, not actual IDOR
methodology. Fill in every bracketed section below with your own knowledge.]

## Attack Surface

[Where to look for this class on a target — your own knowledge goes here.]

## Detection Techniques

[How you identify candidate instances — your own methodology, in the order you'd apply it.]

## Exploitation & Validation

[Your own steps for proving a candidate is real and demonstrating impact safely, including how
you handle testing with authorized multi-account setups.]

## False Positives

[Patterns that look like IDOR but aren't, from your own experience.]

## Impact

[What a confirmed IDOR instance typically allows an attacker to do.]

## Reporting Notes

[How you score severity for this class (e.g. horizontal vs. vertical), what evidence is
non-negotiable, common write-up mistakes to avoid.]

---

Supporting files for this vulnerability class live alongside this README:

- `wordlists/` — identifier/parameter names to probe for hidden ID-taking endpoints
- `payloads/` — anything relevant (e.g. ID-pattern generators)
- `scripts/` — helper scripts (account-pair diff tools, enumeration helpers, etc.)

`idor-agent` reads this file first, then checks these three directories and uses whatever it
finds directly via `Bash`.
