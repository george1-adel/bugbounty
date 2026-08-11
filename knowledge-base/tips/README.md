---
name: tips
description: A running collection of small, user-curated bug-bounty tips (gathered from social media / the field). tips-agent reads this file for every engagement and tries the applicable tips against the target. Not a structured methodology — a grab-bag of quick, high-signal tricks that don't belong to one vuln class.
---

# Tips

George drops small field tips here as he collects them (from Twitter/X, write-ups, talks, etc.).
`tips-agent` reads this file on every engagement and **tries the ones that apply** to the current
target's surface — the quick tricks that don't fit neatly into one vulnerability class's file.

This file is **the user's own content** — add tips freely, in any words. Keep each one short. A light
format that helps the agent act on it (optional, use what fits):

```
- <the tip, in one line> — applies when: <where/trigger it's relevant> — try: <the concrete thing to do>
```

Example of the *format* only (replace with your real tips):

```
- <short trick> — applies when: <this kind of endpoint/param/header exists> — try: <the request/step>
```

Guidance the agent follows when using these:
- Only try a tip whose trigger actually exists on this target; skip the rest and say so.
- Stay in scope; heavy/outbound tips (fuzzing, mass requests, OOB) run on the VPS, not locally.
- A hit is a **candidate** — hand it back for validation, don't file it directly.

---

## Tips

[Add your collected tips below, one per line/block. This list starts empty — the agent will report
that there are no tips yet until you populate it.]
