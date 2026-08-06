---
name: sql_injection
description: SQL injection detection, exploitation, and validation — error-based, blind, UNION-based, and second-order
---

# SQL Injection

[Plain-language definition — replace with your own. This file is a structural example only:
it shows how a knowledge-base directory should be organized and documented, not actual SQLi
methodology. Fill in every bracketed section below with your own knowledge.]

## Attack Surface

[Where to look for this class on a target — your own knowledge goes here.]

## Detection Techniques

[How you identify candidate instances — your own methodology, in the order you'd apply it.]

## Exploitation & Validation

[Your own steps for proving a candidate is real and demonstrating impact safely.]

## False Positives

[Patterns that look like SQLi but aren't, from your own experience.]

## Impact

[What a confirmed SQLi instance typically allows an attacker to do.]

## Reporting Notes

[How you score severity for this class, what evidence is non-negotiable, common write-up
mistakes to avoid.]

---

Supporting files for this vulnerability class live alongside this README:

- `wordlists/` — parameter names, error fingerprints, etc.
- `payloads/` — payload corpora specific to SQL injection
- `scripts/` — helper scripts (spray tools, timing harnesses, etc.)

`sqli-agent` reads this file first, then checks these three directories and uses whatever it
finds directly via `Bash`.
