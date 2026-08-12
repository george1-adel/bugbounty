# Investigations

One folder per lead: `investigations/<lead-slug>/` — working notes plus the request/response
artifacts that back every FACT claimed about it.

This is where a candidate lives **before** it is confirmed. The pipeline in `CLAUDE.md` is
single-hop and gated, and this folder is the gate made physical:

```
tester finds something        → investigations/<lead>/   (notes + artifacts)
      ↓ orchestrator decides
validator-agent reproduces    → investigations/<lead>/   (independent evidence, or refutation)
      ↓ confirmed only
reporter-agent writes         → reports/<finding>.md + reports/INDEX.md
```

**A lead is not a finding.** It graduates only when `validator-agent` has independently reproduced
it — not when the tester that found it sounds confident. Refutations are recorded too: a refuted
lead keeps its folder, and its row goes in `tested.md` → Refuted candidates.

## What belongs in a lead folder

| file | what it holds |
|---|---|
| `notes.md` | the working narrative — every line tagged FACT / HYPOTHESIS / ASSUMPTION |
| `req-*.txt` / `resp-*.txt` | the raw requests and responses that prove each FACT |
| `chain.md` | only when impact crosses more than one entrypoint or class — copy `chain.template.md` |
| `poc.*` | the minimal reproduction, once there is one |

Name artifacts so the pointer in `tested.md` resolves without guessing:
`investigations/orders-uid-bola/resp-user-b-reads-user-a.txt`.

## Rules

- **Redact credentials in every artifact.** A live cookie or token stays in `state/session.md` and
  is referenced by label. A PoC that pastes a real session is not shippable to the program.
- **Access only the minimum data needed to prove the class.** Two self-owned accounts, never a real
  third party's data — this is a rule of engagement, not a preference (`SCOPE.md`).
- **Keep the negative artifacts too.** The response that made you rule something out is the
  evidence behind a `not-vuln` row in `tested.md`, and without it that row is downgraded to
  `partial`.
- **Impact must be demonstrated, not inferred.** A lead whose impact can only be argued is not
  finished — that is exactly what `validator-agent` is for, and what the user's filing standard
  requires.
