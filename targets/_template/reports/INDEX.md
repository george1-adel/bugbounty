# <COMPANY> — Reports Index

> **Maintained by `reporter-agent` only.** No other agent, and not the orchestrator, writes into
> `reports/`. A finding is not filed because it was mentioned in a summary — it is filed when the
> file below exists.
>
> Two uses: the dedup check before writing a new report, and the Checkpoint-2 / final summary.

| date | target | vuln class | severity (CVSS) | file | status |
|------|--------|-----------|-----------------|------|--------|
| | | | | | |

**Status values:**

- **Filed** — the report file exists locally, not yet submitted to the program
- **Held** — deliberately not submitted, with the reason stated below
- **Submitted <date>** — sent to the program
- **Triaged / Accepted / Duplicate / N-A / Resolved** — the program's own outcome, with its date

## Before filing — dedup check

Two candidates are **one report** when they share a `fix_locus` (see `tested.md`). Filing them
separately does not pay more: programs apply systemic-issue decay to the second, third, and fourth.

Also check them against `SCOPE.md` → **Non-qualifying**: a finding on that list is not a low
severity, it is not reportable at all.

## Held reports — and what would release them

> A report whose impact is argued rather than shown stays here. Record exactly what evidence is
> missing, so a later session knows what to go get instead of re-litigating whether to submit.

| report | what is proven | what is missing | what would close the gap |
|---|---|---|---|
| | | | |

## Cross-variant applicability

> Where a program runs country or locale variants of the same application, a bug on one usually
> applies to all. Most programs want **one** report noting that, and treat per-variant filings as
> duplicates — check `SCOPE.md` → Rules of engagement.

- <finding · which variants it also applies to · noted in the report?>
