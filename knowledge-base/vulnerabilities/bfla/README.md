---
name: bfla
description: Broken Function-Level Authorization detection, exploitation, and validation — access to functions/endpoints beyond a user's role
---

# Broken Function-Level Authorization (BFLA)

[Plain-language definition — replace with your own. This file is a structural example only:
it shows how a knowledge-base directory should be organized and documented, not actual BFLA
methodology. Fill in every bracketed section below with your own knowledge.]

## Attack Surface

[Where to look for this class on a target — your own knowledge goes here.]

## Detection Techniques

[How you identify candidate instances — your own methodology, in the order you'd apply it.]

## Exploitation & Validation

[Your own steps for proving a candidate is real and demonstrating impact safely.]

## False Positives

[Patterns that look like BFLA but aren't, from your own experience.]

## Impact

[What a confirmed BFLA instance typically allows an attacker to do.]

## Reporting Notes

[How you score severity for this class, what evidence is non-negotiable, common write-up
mistakes to avoid (e.g. horizontal vs. vertical function-level access — your own knowledge goes here).]

---

Supporting files for this vulnerability class live alongside this README:

- `wordlists/` — parameter names, paths, fingerprint strings, etc. specific to this class
- `payloads/` — payload corpora / exploit templates specific to this class
- `scripts/` — helper scripts (spray tools, differential-timing harnesses, PoC builders, etc.)

`bfla-agent` reads this file first, then checks these three directories and uses whatever it
finds directly via `Bash`.
