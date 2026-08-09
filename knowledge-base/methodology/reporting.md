---
name: reporting
description: Report template and severity standard used by reporter-agent for every filed finding
---

# Reporting Standard

`reporter-agent` reads this file for every report it files. It defines the required report
structure and where your own severity/scoring judgment plugs in — fill in the bracketed parts.

## Required Report Fields

Every report `reporter-agent` writes to `reports/` must include, in this order:

1. **Title** — vulnerability class + affected endpoint/component, concise
2. **Severity** — [your own scale/method here, e.g. CVSS version and how you adjust it, or a
   custom Critical/High/Medium/Low rubric]
3. **Description** — what the vulnerability is, in this specific target's context
4. **Steps to Reproduce** — exact, numbered, reproducible by someone who wasn't there
5. **Evidence** — requests/responses, payloads, observed impact (concrete, not theoretical)
6. **Business Impact** — [your own framework for translating technical impact into
   business/user impact]
7. **Remediation** — concrete fix guidance; when source is available, an inline patch
   (`fix_before`/`fix_after`-style) derived by `reporter-agent` in the same pass, not deferred

## Severity Scoring

[Your own method here — e.g. which CVSS version, how you handle vulnerability chaining, how you
treat demo/sandbox targets, what you require before assigning Critical/High.]

**Report at the highest demonstrated level (seeded).** For access-control findings, apply the
severity-escalation ladder in `validation.md` before scoring — file at the highest level actually
proven (lower role → outside-org → sensitive data), not the first level that worked.

## One report per GraphQL operation (seeded)

When findings are on GraphQL, **file a separate report for each vulnerable query/mutation**, even
though they all share the single `/graphql` endpoint. Each operation is distinct code with a
distinct fix (and, on most programs, a distinct bounty). Do **not** bundle multiple vulnerable
operations into one report because they share a URL. The reverse also holds: don't split a single
operation's finding across reports. (See `../protocols/graphql/README.md`.)

## Filename & Index Convention

- File: `reports/<YYYY-MM-DD>-<target-slug>-<vuln-class>-<short-slug>.md`
- Every report gets a one-line entry appended to `reports/INDEX.md`: date, target, vuln class,
  severity, filename, status

## Common Write-Up Mistakes to Avoid

[Your own list — e.g. overstating severity from reachability alone, missing repro steps someone
else could actually follow, vague impact statements.]
