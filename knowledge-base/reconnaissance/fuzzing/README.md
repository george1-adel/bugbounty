---
name: fuzzing
description: Content-discovery / fuzzing methodology for fuzz-agent — brute-force hidden directories, files, parameters, virtual hosts, backups, and API routes on the live subdomains/endpoints recon mapped, driven by criteria (tech stack, extensions, wordlist tier, filters). Runs on the VPS, low-and-slow. Feeds endpoints.md and hands interesting hits back as candidates.
---

# Content Discovery / Fuzzing

`fuzz-agent` reads this first. Goal: find surface that crawling, JS extraction, and archives **miss**
— hidden directories, un-linked files, backups, config files, forgotten API routes, and virtual
hosts — by **brute-forcing** the live hosts recon produced. This is active (many requests) → it runs
on the **VPS**, low-and-slow, inside scope and rules-of-engagement.

Tools (all on the VPS): **`ffuf`** (primary — see the `ffuf` skill for matcher/filter strategy),
**`feroxbuster`** (recursive), **`kr`** (kiterunner — API routes), **`arjun`** (hidden params).
Wordlists: **SecLists at `~/SecLists`** on the VPS (paths below).

## Inputs — what to fuzz, and the criteria that shape it

You're given **targets** (live subdomains from `subdomain-enum-agent`/recon, and the endpoints in
`endpoints.md`) and **criteria**. Let the criteria pick the wordlist, extensions, and filters —
don't blast one giant list at everything:

- **Technology (from recon's fingerprint)** → **extensions**: PHP → `php,phtml,inc,bak`; ASP.NET →
  `aspx,asmx,ashx,config`; Java → `jsp,do,action`; Node/generic → `js,json,txt`; always add the
  generic leak set `bak,old,~,zip,tar.gz,sql,swp,git`.
- **Host type** → **wordlist**: a web app → directory/file lists; an **API** host (404 at root, JSON
  responses) → the API lists + `kr`.
- **Depth / size** → **wordlist tier**: start `raft-small`, escalate to `medium`/`large` only where a
  host looks worth it. On a large-target 100-host batch, fuzz the prioritized hosts, not all.
- **Scope / RoE** → **rate**: `-t` low, add `-p`/`--delay`; never a DoS.

## Wordlists (SecLists on the VPS — `~/SecLists`)

- **Directories/files**: `Discovery/Web-Content/raft-{small,medium,large}-{directories,files}.txt`,
  `Discovery/Web-Content/common.txt`, `Discovery/Web-Content/directory-list-2.3-medium.txt`.
- **API routes**: `Discovery/Web-Content/api/api-endpoints.txt`,
  `Discovery/Web-Content/api/objects.txt`, `Discovery/Web-Content/common-api-endpoints-mazen160.txt`;
  plus `kr` with the `apiroutes`/`routes-large.kite` sets.
- **Backups / secrets**: extensions above + `Discovery/Web-Content/backup-files.txt`,
  `.git`/`.env`/`.svn` probes (`Discovery/Web-Content/...`), `raft-*-files.txt`.
- **Virtual hosts**: `Discovery/DNS/subdomains-top1million-*.txt` (and the engagement's own
  `subdomains.txt`) fuzzed into the `Host:` header.
- **Parameters**: `arjun` (its built-in list) or `Discovery/Web-Content/burp-parameter-names.txt`.

## How to run (on the VPS, low-and-slow)

```bash
# directory/file discovery, tech-matched extensions, auto-calibrate soft-404s
ffuf -u https://TARGET/FUZZ -w ~/SecLists/Discovery/Web-Content/raft-medium-directories.txt \
     -e .php,.bak,.old,.zip,.json -mc all -ac -t 30 -p 0.1 -o out.json -of json
# recursive (careful with depth)
feroxbuster -u https://TARGET -w ~/SecLists/Discovery/Web-Content/raft-medium-directories.txt \
     -x php,bak,zip --depth 2 --rate-limit 50 -o ferox.txt
# API routes
kr scan https://TARGET/ -A apiroutes -x 20
# hidden params on a known endpoint
arjun -u https://TARGET/api/users -m GET,POST
# virtual-host discovery (calibrate against a bogus host first for the baseline size)
ffuf -u https://TARGET/ -H "Host: FUZZ.company.com" -w ~/SecLists/Discovery/DNS/subdomains-top1million-20000.txt -ac
```

**Calibration is mandatory** — auto-calibrate (`-ac`) or manually filter by size/words/lines against
a known-bad path, so wildcard/soft-404 responses don't drown you in false hits. Then filter
(`-fs`/`-fw`/`-fl`/`-fc`) to the real signal.

## What to do with results

- **New valid paths/endpoints** → fold into `<workspace>/state/attack-surface/endpoints.md` (organized
  by function) — this is the main deliverable; it expands every other tester's surface.
- **Interesting hits** → hand back as candidates / route: exposed `.env`/config/backup/`.git` →
  information-disclosure candidate; admin/login panels → auth-family; `403/401` paths →
  `bfla-agent` (403-bypass); an API surface → the API testers. Confirm a hit is real (fetch it) before
  reporting — soft-404/WAF pages mislead.

## False positives & discipline

Soft 404s, wildcard hosts, and WAF challenge pages produce mass false 200s — always calibrate. A
200 to a random path means the host answers everything; filter it out. Respect scope and rate limits;
all high-volume fuzzing runs on the VPS. Recon *maps*; fuzz-agent *brute-forces* — but it still only
discovers, it doesn't exploit (route exploitation to the class specialists).

---

Supporting files: `wordlists/` (a purpose→SecLists-path map). `fuzz-agent` reads this file, then the
`ffuf` skill and `../../methodology/agent_tooling.md`. All fuzzing runs on the VPS.
