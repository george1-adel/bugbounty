---
name: subdomain_enumeration
description: Subdomain enumeration methodology used by subdomain-enum-agent when engagement scope is wildcard/open scope
---

# Subdomain Enumeration

`subdomain-enum-agent` reads this file first, every time it runs. This is where your own
enumeration methodology goes — the structure below is a starting point, replace/extend the
bracketed sections with your own approach and preferred tools.

## Enumeration Techniques

[Your own approach — passive sources (certificate transparency logs, DNS aggregators, search
engines), active sources (brute-force with wordlists, DNS zone walking, permutation), and how you
sequence/combine them.]

## Tools & Sources

[Your own preferred tools and data sources, and when you reach for which.]

## Liveness Validation

[Your own approach to confirming which discovered subdomains are actually alive/serving, versus
stale DNS records.]

## Output Format

[Your own standard for how the final list should be structured — `subdomain-enum-agent`'s own
file already has a default shape (one hostname per line, alive/dead tagged) — put your
refinements here if you want something different.]

---

Supporting files for this methodology live alongside this README:

- `wordlists/` — subdomain brute-force wordlists
- `scripts/` — helper scripts (enumeration pipelines, liveness checkers, etc.)

`subdomain-enum-agent` checks these directories and uses whatever it finds directly via `Bash`.
