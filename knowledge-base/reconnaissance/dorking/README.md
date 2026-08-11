---
name: dorking
description: Google dorking + leak hunting methodology for dorks-agent. Runs curated dork categories (categories/*.txt) SCOPED to the in-scope target via the WebSearch tool (or Google CSE API), harvests exposed files / leaked data / hidden endpoints, and hands hits back as candidates. Passive → local, no VPS.
---

# Google Dorking + Leak Hunting

`dorks-agent` reads this file, then runs every dork category in `categories/*.txt` against the
in-scope target. Goal: surface **exposed files, leaked data/secrets, directory listings, hidden
endpoints, and panels** that crawling misses.

## Hard rules

- **Never scrape `google.com` directly** — it trips Google's CAPTCHA/anti-bot, a line we don't
  cross. Query through a real search interface only (below).
- **Always scope every dork to the target.** The GHDB-style dorks in `categories/*.txt` are generic
  — run raw, they return *random internet hosts*, which are **out of scope**. Before running each
  dork, bind it to an in-scope host: append `site:{DOMAIN}` (and **replace** any built-in `site:.edu`
  / `site:.in` / `site:*gov` filter with the target's domain). One in-scope domain per run; iterate
  over the scope's domains. A hit on an out-of-scope host is an observation, never something to test.

## How to run a dork

- **Now (default): the `WebSearch` tool.** Feed the scoped dork string, collect the result URLs.
  Operators (`site:`/`inurl:`/`intitle:`/`filetype:`) are honored best-effort.
- **Better (when keyed): Google Custom Search JSON API.** If `state/google_cse.md` holds an API key +
  CX (a Programmable Search Engine set to "search the entire web"), call it instead — reliable
  operators, ~100 free queries/day:
  ```bash
  # $GKEY / $GCX from state/google_cse.md (gitignored)
  q=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))' "$DORK site:$TARGET")
  curl -s "https://www.googleapis.com/customsearch/v1?key=$GKEY&cx=$GCX&q=$q" | jq -r '.items[]?.link'
  ```

Dorking is **passive** (you query a search engine, not the target) → runs locally, **no VPS**. Be
credit-aware if using the CSE API (100/day) — prioritize the high-value categories.

## Categories

`categories/*.txt` — one file per dork category, added over time. Current:
- `general.txt` — target-scoped `{DOMAIN}` templates (subdomains, API/docs, exposed files, panels,
  error leaks, third-party leaks).
- `vuln_files.txt` — GHDB-style "Vulnerable Files" dorks (dir listings, exposed configs/DB dumps,
  vulnerable CMS/panels) — **scope each to the target**.

New categories drop in as new files here (import a staging list from `dorks-test.txt`).

## What to do with hits

- **URLs / endpoints** → fold into `<workspace>/state/attack-surface/endpoints.md` (they're
  attack surface).
- **Exposed files / leaked data / secrets** → fetch and confirm it's genuinely sensitive and
  in-scope, then hand back as a **candidate finding** (info disclosure / secret leak) for validation
  — don't file it directly.
- **Vet every hit**: Google's cache can be stale (the file may be gone now), and results can include
  out-of-scope or unrelated hosts. Confirm before reporting.
