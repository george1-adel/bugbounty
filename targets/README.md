# `targets/` — the engagement-brain template

This directory holds **one thing**: the scaffold for a single engagement's working directory —
what `CLAUDE.md` calls the *engagement workspace*, `/home/OFFA/hunt/<company>/`.

It is **tooling**, not target data. Nothing real is ever written here.

```
/home/OFFA/bugbounty/targets/_template/   ← this template (in the repo, versioned)
              │
              │  copied at the start of a new engagement
              ▼
/home/OFFA/hunt/<company>/                ← the live workspace (outside the repo, never versioned)
```

## Why this exists

The workspace `CLAUDE.md` describes (`SCOPE.md`, `COVERAGE.md`, `state/`, `reports/`) is the
*minimum*. It records **what was dispatched**. It does not record **what the target taught you** —
the architecture you pieced together, the patterns in how they build, the probe you already sent
and must not send again, the hypothesis you rejected and why.

An engagement that spans days or weeks loses all of that between sessions. This template adds the
files that carry it, so session five starts smarter than session one instead of re-deriving the
same conclusions.

## How it is used

At the start of a new engagement, the orchestrator copies the template and fills the placeholders:

```bash
mkdir -p /home/OFFA/hunt/<company>
cp -r /home/OFFA/bugbounty/targets/_template/. /home/OFFA/hunt/<company>/
```

Then every sub-agent is handed `/home/OFFA/hunt/<company>/` as its workspace root, exactly as
`CLAUDE.md` already requires. Every `state/…` and `reports/…` path in the agent files resolves
inside it unchanged — the template keeps our existing names, it does not rename our contract.

`TARGETS.md.example` is the registry of engagements. Copy it to `targets/TARGETS.md` on first use;
that copy names live engagements, so it is gitignored.

## What is in the template

| file | what it carries | who writes it |
|---|---|---|
| `SCOPE.md` | the authorization boundary, verbatim + a machine-matchable allowlist + standing user decisions | orchestrator |
| `scope-evidence.md` | where the scope statement came from, so a later session can tell a user instruction from a program policy | orchestrator |
| `COVERAGE.md` | read-first map: status, RoE quick card, and the dispatch log | orchestrator |
| `target.md` | the **brain** — architecture, and the patterns you learned about how they build | orchestrator |
| `accounts.md` | the controlled principals; without two of them, `idor-agent`/`bfla-agent` cannot start | `recon-agent` |
| `attack-surface.md` | ranked `entrypoint × vuln_class` matrix — the Checkpoint-1 dispatch plan, as a table | orchestrator, from recon |
| `user-flows.md` | the journeys a user of the app takes — what business-logic testing is built from | `recon-agent` |
| `hypotheses.md` | the testing backlog, ranked, each one testable | orchestrator |
| `clusters.md` | hosts sharing a backend — test a representative, not all N | `recon-agent` |
| `tested.md` | **one row per probe actually sent** — the anti-re-test ledger | orchestrator, from tester reports |
| `observations.tsv` · `runs.tsv` · `logs/tools.tsv` | append-only ledgers: facts, bounded runs, tool invocations | all |
| `state/attack-surface/endpoints.md` | the master endpoint inventory (`CLAUDE.md`'s dispatch map) | `recon-agent` |
| `state/recon/*.md` | normalized recon output, one file per surface | `recon-agent`, `subdomain-enum-agent`, `shodan-agent`, … |
| `applications/<host>/` | deep per-application map (roles, trust boundaries, auth flow, features) | `recon-agent` |
| `investigations/<lead>/` | working notes + artifacts for one lead, before it is confirmed | testers, via the orchestrator |
| `reports/INDEX.md` | the filed-report index | `reporter-agent` **only** |
| `raw/` | local copies of artifacts pulled back from the VPS | all |

## How it maps onto the pipeline in `CLAUDE.md`

Nothing here replaces the pipeline — it gives each stage a place to write.

```
Step 0  scope          → SCOPE.md · scope-evidence.md
Step 1  recon          → state/recon/* · state/attack-surface/endpoints.md · clusters.md
                         user-flows.md · accounts.md · applications/<host>/ · target.md
CHECKPOINT 1           → attack-surface.md (ranked) + hypotheses.md = the dispatch plan
Step 2  testers        → tested.md (every probe) · investigations/<lead>/ (the promising ones)
        validator      → tested.md result column · COVERAGE.md status
        reporter       → reports/<finding>.md + reports/INDEX.md
CHECKPOINT 2           → COVERAGE.md + reports/INDEX.md read together
```

## Two rules that do not bend

1. **`reports/` is `reporter-agent`'s alone.** A lead lives in `investigations/` until
   `validator-agent` confirms it. Writing a report anywhere else does not file it.
2. **Scope gates execution.** `SCOPE.md` is not context to reason around — an asset that is not
   listed is not touched, and no sub-agent is dispatched against it. Scope changes are an explicit
   edit made on the user's instruction, never inferred. (`CLAUDE.md` → Step 0.)

## Ledger schemas

The three TSVs are the machine-readable half of the workspace. They exist because prose files
answer *"what do we think?"* and a ledger answers *"what actually happened, and when?"* — and only
the second one survives a session boundary intact.

### `runs.tsv` — one row per bounded agent run

| column | meaning |
|---|---|
| `run_id` | `R-001`, `R-002`, … — referenced from `tested.md` so a probe traces back to its run |
| `date` | when it was dispatched |
| `agent` | which sub-agent (`recon-agent`, `idor-agent`, …) |
| `selector` | **what it was pointed at** — the host list, endpoint set, or batch file |
| `sources` | what it drew on (`subdomains.txt`, `endpoints.md`, Shodan, VirusTotal, wordlist tier) |
| `budget` | the bound you set — request count, wordlist size, time, rate |
| `status` | `dispatched` · `complete` · `partial` · `aborted` · `blocked` |
| `result` | one line: what came back |
| `output_ptr` | where its output landed |
| `limitations` | **what it did not cover** — the most valuable column in the file |
| `resume_from` | where a re-run should pick up |
| `scope_asof` | the date of the `SCOPE.md` it ran under, so a later scope change is visible |

A run is never "the phase". Recon over 40 hosts with a small wordlist and recon over the same 40
with a large one are two runs, and the second is not a repeat.

### `observations.tsv` — one row per atomic fact

`date · subject · predicate · object · confidence · source · evidence`

Subject-predicate-object so facts can be counted across the estate:
`2026-01-31 · api.acme.com · runs · nginx 1.18 · observed · recon-agent · raw/http/api-headers.txt`

`confidence` = `observed` (you saw it) · `reported` (a source said so) · `inferred` (deduced).
`evidence` points at the artifact — a fact with no evidence pointer is an opinion with a date.

Counting across this file is what surfaces the patterns in `target.md`: twelve hosts sharing a
header is a pattern, and no single prose file would have shown it.

### `logs/tools.tsv` — one row per tool invocation

`ts · agent · tool · exit · summary · argv`

The audit trail. It answers "what was actually sent to this target, by whom, when" — which matters
when a program asks, when something breaks, and when you need to know whether a negative result
came from a command that actually ran.

## Ledgers are append-only

`tested.md`, `runs.tsv`, `observations.tsv`, and the standing-decisions table in `SCOPE.md` are
appended to, never rewritten. When something stops being true, add a row saying so and when —
a conclusion that held for three weeks explains three weeks of findings. Editing the old row
destroys the evidence that the target changed.
