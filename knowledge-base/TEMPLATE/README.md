---
name: <vuln_class_slug>
description: <one-line description of what this vulnerability class covers and when a tester agent should be pointed here>
---

# <Vulnerability Class Name>

[Plain-language definition: what condition makes this vulnerability possible, in general terms.]

## Attack Surface

[Where to look: what kinds of endpoints, parameters, features, or components typically expose
this class. Your own knowledge goes here.]

## Detection Techniques

[How to identify candidate instances. Your own methodology, in the order you'd actually apply it.]

## Exploitation & Validation

[Your own steps for proving a candidate is real and demonstrating impact safely — what counts as
sufficient evidence, what to stop short of.]

## False Positives

[Patterns that look like this vulnerability but aren't, from your own experience — this is what
`validator-agent` leans on most heavily.]

## Impact

[What a confirmed instance of this vulnerability typically allows an attacker to do.]

## Reporting Notes

[Anything specific this class needs at report time — how you score severity for it, what evidence
is non-negotiable, common write-up mistakes to avoid.]

---

Supporting files for this vulnerability class live alongside this README:

- `wordlists/` — parameter names, paths, fingerprint strings, etc. specific to this class
- `payloads/` — payload corpora / exploit templates specific to this class
- `scripts/` — helper scripts (spray tools, differential-timing harnesses, PoC builders, etc.)

The tester agent for this class is told to `Read` this file first, then check these three
directories and use whatever it finds directly via `Bash`, instead of improvising from memory.
