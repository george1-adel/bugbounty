---
status: none
---

# Engagement Scope

**There is no active engagement.** This file is read by the orchestrator (`CLAUDE.md`, Step 0) at
the start of every session — an empty scope means nothing is authorized, and nothing may be tested
or dispatched against.

## Starting a new engagement

1. Ask the user for the target and the **scope type** — do not infer it from the shape of what was
   typed (`CLAUDE.md` → "Determine scope type — ask, don't assume").
2. Create the workspace and scaffold it from the template:

   ```bash
   mkdir -p /home/OFFA/hunt/<company>
   cp -r /home/OFFA/bugbounty/targets/_template/. /home/OFFA/hunt/<company>/
   ```

3. Fill `/home/OFFA/hunt/<company>/SCOPE.md` — the full scope form lives there: program, reward
   grid, authorized assets, the non-qualifying list, rules of engagement, and standing decisions.
   See `targets/README.md` for what every file in the workspace is for.
4. Record the engagement in `targets/TARGETS.md`.

The workspace copy is the authority for that engagement. This file stays as the marker of what, if
anything, is currently live in the repo.
