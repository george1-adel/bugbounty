---
name: subdomain_enumeration
description: Subdomain enumeration for subdomain-enum-agent (wildcard/open scope). Passive-first, DNS-resolve to confirm existence, output ONE deduped file. Deliberately light on brute-force/permutations; liveness-classify + cloud-filter + batching are recon-agent's job, not this agent's.
---

# Subdomain Enumeration

Goal: from a wildcard (`*.example.com`), produce **one deduplicated, DNS-resolved list of hostnames**
that actually exist — cheaply and quietly. Passive sources give most of the value; a DNS-resolve
pass is the real quality gate. Brute-force and permutations are **reduced on purpose** (noisy, low
marginal yield). You stop at "these names resolve" — `recon-agent` does HTTP liveness-classify,
cloud-filtering, and 100-host batching on your list afterward, so don't duplicate any of that here.

## Output — one file, never a folder tree

The **only** persistent deliverable is `state/attack-surface/subdomains.txt` (one hostname per line,
deduped, DNS-resolved). Do all per-tool scratch in a temp dir and delete it — do **not** build a
`subs/<target>/…` tree. Accumulate everything into the one file with `anew`/`sort -u`.

```bash
TARGET="example.com"
OUT="state/attack-surface/subdomains.txt"; : > "$OUT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
RESOLVERS="$HOME/wordlists/resolvers.txt"
```

## 1. Passive sources (always — this is the core)

Certificate-transparency / DNS-aggregator sources are near-zero-noise and give the bulk of results.
Run **a few** representative ones and merge — more sources help, but 2–3 good ones is enough; don't
treat every tool as a mandatory separate step. API keys (subfinder/amass config, `~/.tokens`) only
thicken output — missing = thinner, never fatal.

```bash
subfinder -d "$TARGET" -all -silent            | anew "$OUT"
assetfinder -subs-only "$TARGET"               | anew "$OUT"
curl -s "https://crt.sh/?q=%.${TARGET}&output=json" | jq -r '.[].name_value' | sed 's/\*\.//g' | anew "$OUT"
# optional extras if available/configured: amass enum -passive, findomain, gau|unfurl -u domains,
#   github-subdomains / gitlab-subdomains (-t ~/.tokens)
```

### API keys & config files (this is what makes passive worth running)

The passive sources read their API keys from fixed config paths — **fuller keys = far more
results**. A missing file just thins output (never fatal), but keep these populated:

| Tool | Config path(s) | Holds |
|------|----------------|-------|
| `subfinder` | `~/.config/subfinder/provider-config.yaml`, `~/.config/subfinder/config.yaml` | provider API keys + settings |
| `amass` | `~/.config/amass/config.yaml`, `~/.config/amass/datasources.yaml` | data sources + API keys |
| `findomain` | `~/.config/findomain/config.toml` | source API keys |
| `github-subdomains` / `gitlab-subdomains` | `~/.tokens` | GitHub/GitLab personal access tokens |

```bash
# Sanity-check keys/tokens before the passive run (warn, don't block):
for f in ~/.config/subfinder/provider-config.yaml ~/.config/amass/config.yaml \
         ~/.config/findomain/config.toml ~/.tokens; do
  [ -s "$f" ] && echo "[ok]   $f" || echo "[warn] missing/empty: $f (results will be thinner)"
done
```

## 2. DNS-resolve (confirm existence — the main filter)

Passive lists are full of stale/dead names. Resolving is what makes the list trustworthy, and it
replaces heavy brute-force as the quality gate.

```bash
puredns resolve "$OUT" -r "$RESOLVERS" -w "$TMP/resolved.txt"    # or: dnsx -l "$OUT" -silent
sort -u "$TMP/resolved.txt" -o "$OUT"
```

## 3. Active brute-force — LIGHT, optional (reduced deliberately)

Mass brute-force with 100k+ wordlists is noisy and low-yield next to passive+resolve. Only do a
**small, focused** brute when passive came back thin, with a **short** wordlist, and resolve
immediately. Skip it entirely for a single in-scope root, or when passive already produced plenty.

```bash
shuffledns -d "$TARGET" -w "$SHORT_WORDLIST" -r "$RESOLVERS" -mode bruteforce -silent | anew "$OUT"
```

**Permutations (gotator) and recursive re-enumeration are OFF by default** — high noise and they pull
out-of-scope siblings. Only reach for them on a large open scope after passive + light-brute has
plateaued, and always resolve the output before merging.

## 4. Optional pivots (large open scope only)

One-liners, not phases — use sparingly, they're the noisy tail. For each: extract in-scope
`*.${TARGET}`, resolve, then `anew "$OUT"`.
- **TLS SANs**: `cero "$TARGET" | sed 's/^\*\.//' | sort -u`
- **CSP/CNAME**: `httpx -csp-probe` on the list; `dnsx -cname -l "$OUT"`
- **JS scrape**: `gospider`/`SubDomainizer` on a few live roots for hostnames in bundles
- **Analytics-ID / relationship** pivots for acquisitions

## Adaptive execution (short)

The commands here are reference defaults — tool flags drift. If one errors: read stderr, check
`TOOL -h` / `-version`, fix the flag, retry; install or substitute an equivalent source if missing;
only skip after a genuine failure and note which source and why. Reaching the objective (this
source's names merged into `$OUT`) matters more than matching this file's exact syntax.

## Hand-off (fits our pipeline)

- **Deliverable**: `state/attack-surface/subdomains.txt` — deduped, DNS-resolved hostnames, one per
  line. That's it.
- **Do NOT** HTTP-probe/liveness-classify, cloud-filter, screenshot, or batch here — `recon-agent`
  does all of that on your list (see `attack_surface_mapping.md`). Duplicating it wastes the shared
  sandbox.
- **Report back**: total found, how many resolved, which sources actually hit, and anything
  skipped/rate-limited.

---

Supporting files alongside this README:
- `wordlists/` — keep a **short** brute-force list here (used only for the light Phase-3 brute)
- `scripts/` — optional single-file pipeline helper

`subdomain-enum-agent` reads this file first and uses these directly via `Bash`.
