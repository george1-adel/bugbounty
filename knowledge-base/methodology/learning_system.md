---
name: learning_system
description: The project's self-learning system — how the orchestrator turns mistakes (false positives, blocked payloads, dead-ends) and positives (working scenarios, bypasses) into durable knowledge, WITHOUT letting one target rewrite the general methodology. Two strictly separated tiers: Tier-1 target-scoped learnings live in the engagement workspace and never touch the core skills; Tier-2 general learnings are only *candidates* until you approve promotion into the knowledge-base via /learn-review. Hybrid with claude-reflect (captures your typed corrections). Read by the orchestrator; the review is human-gated.
---

# Self-Learning System (two-tier, human-gated promotion)

The project improves from experience — but with a hard boundary the user set: **a lesson that helped
on one target must never silently rewrite the general methodology.** A scenario that worked on
target A is *added* for target A; it does not edit the shared skill's scenario. So learning is split
into two strictly separated tiers, and the only path from target-specific to general is an **explicit
human approval**.

## The two tiers

### Tier 1 — target-scoped (lives in the engagement workspace, NEVER touches core)
- **Where**: the **engagement-brain** files already *are* Tier-1 — `$HOME/hunt/<company>/target.md` (the
  brain: architecture + how they build), `tested.md` (what was probed, `blocked`/dead-end distinct from
  not-vuln), and `investigations/<lead>/` (working multi-step scenarios). No separate learnings file.
- **What**: anything true *for this target only* — "their CloudFront WAF blocks `<svg>` but
  `<object data=javascript:>` passes", "auth needs this 2-step dance", "endpoint `/legacy/*` is a
  rabbit hole, skip it", "the chain login→profile→export leaked PII here". Additional scenarios that
  apply to this app.
- **Who writes it**: the orchestrator, during and at the end of the engagement, harvesting from
  sub-agent returns and the append-only ledgers (`observations.tsv`/`runs.tsv`).
- **Who reads it**: the orchestrator on **resume** of this company (ties into
  `[[../../CLAUDE]]` → "Resume") and when dispatching agents *for this company* — it
  injects the relevant target learning into the task string, scoped to this target only.
- **Hard rule**: Tier-1 is additive and isolated. It **never** edits a
  `knowledge-base/**` skill or `CLAUDE.md`. A scenario for target A stays with target A.

### Tier 2 — general / cross-target (candidates only; promoted ONLY with your approval)
- **Where (staging)**: `$HOME/hunt/_learnings/candidates.md` — a queue of *proposed*
  general lessons, outside the repo (engagement-derived, off git).
- **What qualifies**: a lesson that is genuinely target-independent — a recurring false-positive
  pattern seen across **multiple** targets, a genuinely new technique, a methodology gap or a tooling
  fix. The default is always Tier-1; only clear generalizations become Tier-2 candidates.
- **Promotion**: **never automatic.** The orchestrator only *appends a candidate* to
  `candidates.md`; it must **never** edit a `knowledge-base/**` file or `CLAUDE.md` on its own. The
  candidate becomes real methodology only when you run **`/learn-review`** and approve it — then it's
  written into the correct knowledge-base file / `CLAUDE.md`.
- **Respects the standing rule**: you author vulnerability-methodology content; the system proposes
  *structure and candidates*, you approve the *content*. (Same rule as `add-knowledge`.)

## Signal sources (what the orchestrator learns from)

| Signal | Tier (default) | Example |
|---|---|---|
| Your typed correction to me | 1 or 2 (you decide in review) | "no, recon should flag not test 403s" |
| `validator-agent` verdict = false positive | 1 (2 if recurring across targets) | a reflection that wasn't exploitable — what pattern misled us |
| A scenario/chain that **found a real bug** | 1 (2 if the *technique* generalizes) | login-CSRF→stored-XSS chain worked here |
| Dead-end / wasted effort | 1 | "their `/api/v1` is deprecated, everything's on `/api/v3`" |
| Blocked payload / WAF behavior | 1 (almost always target-specific) | which encodings their WAF lets through |
| A tooling/flag mistake repeated across targets | 2 candidate | "httpx needs `-fr` here or it misses redirects" |

## Flow

**During an engagement (capture):**
1. When a sub-agent returns (or checkpoints) something that reads as a mistake or a positive, the
   orchestrator records it in the engagement-brain (Tier-1) — a durable conclusion goes in `target.md`,
   a probe/result in `tested.md`, a working chain in `investigations/<lead>/` — with the concrete detail
   and where it applies on this target.
2. If — and only if — the lesson looks target-*independent*, ALSO append a one-line **candidate** to
   `$HOME/hunt/_learnings/candidates.md` with: the lesson, why it might generalize, the target
   it came from, and the suggested knowledge-base destination. Do **not** touch the destination file.

**On resume / dispatch (use):**
3. On resuming a company, read its `target.md` / `tested.md` and fold the relevant items into the plan
   and into each agent's task ("on this target, their WAF … so start with …"). Target-scoped only.

**Promotion (human-gated, `/learn-review`):**
4. You run `/learn-review`. It reads `candidates.md` **and** claude-reflect's queue
   (`~/.claude/learnings-queue.json`, your typed corrections), presents each with its evidence, and on
   your explicit approval writes the generalized lesson into the right place:
   - a technique/detection detail → the matching `knowledge-base/vulnerabilities/<class>/` or
     `technologies/<tech>/` file (you approve the wording — you own methodology content);
   - an orchestration/dispatch/workflow rule → `CLAUDE.md`;
   - a tooling fact → `knowledge-base/methodology/agent_tooling.md`.
   Approved candidates are removed from `candidates.md`; declined ones can be kept or dropped.

## claude-reflect (the "hybrid" half)

`claude-reflect` is installed only as a **capture** convenience: its hooks watch your typed prompts and
queue your corrections/`remember:` markers to `~/.claude/learnings-queue.json`. We do **not** use its
own `/reflect` to write files (it would bypass the Tier-1/Tier-2 separation). Instead, **`/learn-review`
reads its queue** and routes each item through the same human-gated, tier-aware promotion above.

---

Read by the orchestrator (`CLAUDE.md` → "Self-learning"). The promotion step is the `/learn-review`
command. The boundary is the point: **targets teach the workspace; only you teach the methodology.**
