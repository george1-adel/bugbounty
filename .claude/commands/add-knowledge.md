---
description: Merge raw vulnerability notes/checklists you provide into this project's structured knowledge-base — organizes and translates, never invents technique content of its own
argument-hint: [vuln-class-slug] [file-or-files...]
---

# Add Knowledge

You are doing knowledge-base curation, not target testing — this command has nothing to do with
`CLAUDE.md`'s orchestrator/scope rules (no target is involved), so none of those restrictions
apply here. Use `Read`, `Write`, `Edit`, `Bash`, `Glob` freely for this task.

**The hard rule that does apply, same as everywhere else in this project: you do not author
vulnerability methodology, payloads, or technique content from your own knowledge.** Your job is
to take material the user hands you and organize/translate/structure it into this project's
format — nothing more. If the source material doesn't cover something a section normally has,
leave that section's bracketed placeholder as-is rather than filling it in yourself.

## Input

`$ARGUMENTS` — first token is the vulnerability class slug (must match, or will become, a
directory under `knowledge-base/vulnerabilities/<slug>/`); the rest are one or more file paths to
ingest. If the class is ambiguous or missing, ask before doing anything else.

## Steps

1. **Resolve the target class directory.**
   - If `knowledge-base/vulnerabilities/<slug>/` already exists, you're merging into it — read its
     current `README.md` first so you know what's already there and don't duplicate it.
   - If it doesn't exist yet, this is a new class: create the directory following
     `knowledge-base/TEMPLATE/` exactly (`README.md` skeleton + empty `wordlists/`, `payloads/`,
     `scripts/`). Flag to the user afterward that a new tester agent
     (`.claude/agents/<slug>-agent.md`, following the pattern of any existing tester agent — e.g.
     `sqli-agent.md`) and a `CLAUDE.md`/roster update would be needed for the orchestrator to
     actually dispatch this class — don't create the agent file yourself unless asked, this
     command is scoped to knowledge content only.

2. **Read every source file given in `$ARGUMENTS` in full** before writing anything.

3. **Ask the user one thing before merging**: should the raw source file(s) be archived into
   `knowledge-base/vulnerabilities/<slug>/references/` (full copies, for provenance), or just
   cited by name/URL/description in the README's References section without copying? Both
   patterns exist in this project already (`ssrf/references/` has full copies;
   `file_upload/README.md` cites its sources without copying them) — don't assume, ask which the
   user wants this time.

4. **Merge into `README.md`**, following the exact section structure every other class in this
   project uses: `## Attack Surface`, `## Detection Techniques`, `## Exploitation & Validation`,
   `## False Positives`, `## Impact`, `## Reporting Notes`, `## References`, plus the closing
   "Supporting files" note. Organize and translate to English for consistency with the rest of
   the knowledge base. Deduplicate against what's already there rather than repeating it.

5. **Pull concrete reusable material out of prose and into files**: payload strings →
   `payloads/*.txt` or `payloads/*.md`, parameter/fingerprint lists → `wordlists/*.txt`, runnable
   helpers → `scripts/`. Look at `ssrf/payloads/` and `file_upload/payloads/` as the reference
   pattern for how granular to split things (one file per coherent technique family, not one
   giant dump). Update the README's closing "Supporting files" note to list whatever you added.

6. **Before finishing, grep the new/changed files** for anything that looks like a real secret
   (API keys, tokens, private-key headers) — this project has had real credentials pasted into
   chat before, so don't skip this check.

7. **Report back**: what was merged, which files were created/changed, and which sections (if
   any) are still open bracketed placeholders because the source material didn't cover them.

8. **Remind the user to commit and push** (mention it, don't do it without being asked) — this
   environment has occasionally lost uncommitted working-tree changes between sessions, so
   uncommitted knowledge-base work is genuinely at risk of being lost, not just a tidiness nit.
