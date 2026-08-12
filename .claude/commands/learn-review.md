---
description: Human-gated review of learning candidates — promotes cross-target lessons into the knowledge-base / CLAUDE.md only with your explicit approval. Reads both the project Tier-2 queue and claude-reflect's capture queue. Never touches core methodology without a yes.
argument-hint: [--dry-run] [--target <company>]
---

# Learn Review (Tier-2 promotion — human-gated)

You are curating the project's **general** methodology from accumulated learnings. This is the ONLY
path from target-specific experience into the shared knowledge-base. Read
`knowledge-base/methodology/learning_system.md` first if you haven't — it defines the two tiers and
this promotion gate.

**Two hard rules (do not break either):**
1. **Nothing is written to `knowledge-base/**` or `CLAUDE.md` without the user's explicit per-item
   approval.** You propose; the user disposes. Default to NOT promoting.
2. **You do not author vulnerability-methodology content.** For a technique/payload/detection lesson,
   you may only re-organize the wording the *learning itself* carries; if promoting it would require
   inventing methodology detail, stop and ask the user to write it (same rule as `add-knowledge`).

## Inputs

- **Project Tier-2 queue**: `$HOME/hunt/_learnings/candidates.md` — cross-target candidates the
  orchestrator logged during engagements.
- **claude-reflect queue**: `~/.claude/learnings-queue.json` — your typed corrections/`remember:`
  markers captured by the plugin hooks (may be absent if the plugin isn't installed — that's fine).
- **(context)** the destination files: `CLAUDE.md`, `knowledge-base/vulnerabilities/*/README.md`,
  `knowledge-base/technologies/*/README.md`, `knowledge-base/methodology/*.md`.

`--dry-run` = show what would be promoted and where, write nothing. `--target <company>` = also surface
that company's `target.md`/`tested.md` and help you decide which of its Tier-1 items deserve to become
candidates (it does NOT auto-promote them).

## Steps

1. **Load both queues.**
   - Read `$HOME/hunt/_learnings/candidates.md` (skip gracefully if empty/absent).
   - Read `~/.claude/learnings-queue.json` (skip gracefully if absent). Each item there is a raw typed
     correction; treat it as a candidate needing classification.
   - If `--target` given, also read `$HOME/hunt/<company>/target.md` and `tested.md`.

2. **Classify each candidate** — for each item decide:
   - **Is it general or target-specific?** If it only makes sense for one target (their WAF, their
     endpoints, their auth quirk) it is **Tier-1** → it does NOT belong in the knowledge-base. Say so
     and leave it in the workspace; don't promote.
   - **If general, what's the destination?**
     - technique / detection / payload for a vuln class → `knowledge-base/vulnerabilities/<class>/README.md`
       (or its `payloads/`/`wordlists/`)
     - a framework/server/CMS behavior → `knowledge-base/technologies/<tech>/README.md`
     - an orchestration / dispatch / workflow / persistence rule → `CLAUDE.md`
     - a tool/flag fact → `knowledge-base/methodology/agent_tooling.md`
     - a cross-cutting technique (parser/param/etc.) → the matching `knowledge-base/methodology/*.md`
   - **Evidence check**: a general candidate should be backed by more than one target OR be obviously
     target-independent. If it's a single-target observation dressed up as general, flag it as weak.

3. **Dedup against the destination.** Grep the proposed destination file for the concept; if it's
   already covered, mark the candidate `already-covered` (merge/skip) rather than duplicating.

4. **Present a summary table**, then use `AskUserQuestion` per promotable item:
   ```
   ┌────┬───────────────────────────────────┬──────────────┬────────────────────────┐
   │ #  │ candidate                         │ tier / dest  │ evidence               │
   ├────┼───────────────────────────────────┼──────────────┼────────────────────────┤
   │ 1  │ <object data=js:> beats more WAFs │ Tier2 → xss  │ seen on 2 targets      │
   │ 2  │ their /api/v1 is dead             │ Tier1 (keep) │ 1 target — not general │
   └────┴───────────────────────────────────┴──────────────┴────────────────────────┘
   ```
   For each **Tier-2** item ask: **Promote / Edit wording then promote / Keep as Tier-1 / Drop**.
   Never present a Tier-1 item as promotable.

5. **Apply only the approved ones.**
   - If the item carries methodology *content* you'd have to author to make it fit → stop and ask the
     user to supply the wording; don't invent it.
   - Otherwise `Edit`/`Write` the approved lesson into its destination, matching that file's format
     (bullet/section style), deduped.
   - Remove promoted items from `candidates.md`; for claude-reflect items, clear them from its queue
     (`echo "[]" > ~/.claude/learnings-queue.json`) only after they're handled — and only if the user
     confirms, so nothing captured is lost.

6. **Report**: what was promoted and to which file, what was kept Tier-1, what was dropped. Remind the
   user to review the diff and commit (don't commit without being asked).

`--dry-run`: do steps 1–4, then print the promotion plan and stop — write nothing, clear nothing.
