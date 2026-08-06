# Coverage Log

Maintained by the orchestrator only. Purpose: let an engagement resume across separate Claude
Code sessions without re-doing recon or re-testing already-covered surfaces. Update this after
every dispatch and every result.

## Attack Surface Snapshot

[Orchestrator: paste/summarize the latest recon-agent map here — assets, endpoints, tech stack —
so a new session doesn't need to re-run recon from scratch. Note the date it was last refreshed.]

## Dispatch Log

| Date | Vuln Class | Surface (endpoint/param) | Agent | Status | Notes |
|------|-----------|---------------------------|-------|--------|-------|
| | | | | pending / testing / no-finding / candidate / validating / reported / refuted | |

Status meanings:
- **pending** — planned at a checkpoint, not yet dispatched
- **testing** — tester agent dispatched, awaiting result
- **no-finding** — tester completed, nothing found
- **candidate** — tester reported a candidate, awaiting `validator-agent`
- **validating** — `validator-agent` dispatched
- **reported** — confirmed and filed via `reporter-agent` (see `reports/INDEX.md`)
- **refuted** — validator determined it was a false positive

## Open Leads

[Anything recon or a tester flagged as worth attention but not yet dispatched — carry these
forward between sessions so nothing gets dropped.]
