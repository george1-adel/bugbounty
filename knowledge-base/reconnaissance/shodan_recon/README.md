---
name: shodan_recon
description: Shodan-only IP reconnaissance + targeted CVE extraction, run for every engagement by shodan-agent. Pull ALL in-scope IPs from Shodan, classify them by technology (facet analysis), then extract vulns — nuclei CVE templates matched to each identified product, and manual analysis of the non-product IPs for data leaks/exposures.
---

# Shodan Recon + Targeted CVE Extraction

`shodan-agent` reads this first, every run. The `shodan` CLI is installed and API-keyed on this
machine (`shodan info` shows credits). Shodan queries are **passive** (they hit Shodan's DB, not the
target) — so search/download/parse/stats run **locally**. The vuln-extraction phase (nuclei, opening
IPs) sends real traffic to targets → runs on the **VPS** (see `../../methodology/agent_tooling.md`).

## Phase 1 — Search & pull ALL IPs

Primary query pattern (from the org's TLS certs, live hosts):

```bash
ORG="nasa"                 # the target org/company token
Q='ssl:"'"$ORG"'" 200'     # e.g.  ssl:"nasa" 200
shodan count "$Q"          # how many results exist (the target to fully pull)
```
Other useful pivots to add/try: `org:"<Org Name>"`, `ssl.cert.subject.CN:"<domain>"`,
`hostname:"<domain>"`, and dropping `200` to include non-200 hosts.

**Facet analysis — classify by technology** (this is the "Facet Analysis" view: counts per
technology/title, e.g. Grafana, GitLab, Keycloak, …):

```bash
shodan stats --facets product,http.component,http.title,http.server,port,org,vuln "$Q"
```

**Download EVERYTHING to one file, then parse** (this is the "pull all IPs into the file" step):

```bash
shodan download "$ORG"_shodan "$Q"          # -> <org>_shodan.json.gz  (all results)
shodan parse --fields ip_str,port,hostnames,product,http.component,http.title,http.server,vuln,cpe \
  "$ORG"_shodan.json.gz > ips_raw.tsv
```

**Also pull Shodan's domain view** for each in-scope apex — a passive source that complements the
search (subdomains + DNS records + known hosts, no target traffic):

```bash
shodan domain <target-domain>               # subdomains, DNS records, associated hosts
```

Fold its hostnames/subdomains into the inventory (they can also seed `subdomains.txt`).

**Credit hygiene:** `shodan count` first so you know the cost, `shodan info` for remaining credits;
`download`/`search` consume query credits — be deliberate on huge orgs. Never expose the API key in
committed output.

Write outputs under the engagement workspace: `<workspace>/state/recon/shodan/`.

## Phase 2 — Classify IPs by technology, and verify completeness

- Group the parsed rows **by product / http.component** into per-technology lists
  (`shodan/by-tech/<product>.txt`) and a master `shodan/ips_all.txt`. The `vuln` field is
  Shodan's own CVE flags per host — keep it, it's a priority signal. `cpe` gives product+version.
- Separate a **`shodan/no-product.txt`** bucket: IPs with no identified product/component (generic
  hosts) — these get the manual-analysis pass in Phase 3b.
- **Verify the pull is complete**: `wc -l ips_all.txt` should reconcile with `shodan count "$Q"`
  (download can cap on credits — if short, note it and re-pull the remainder). Do not move to Phase 3
  until extraction + classification are confirmed complete (or the gap is logged).

**Scope filter (hard):** `ssl:"<org>"` is broad and returns hosts that may be out of the authorized
bug-bounty scope. Cross-check every IP against `<workspace>/SCOPE.md` before any Phase-3 traffic.
In-scope only get scanned; the rest are listed as out-of-scope observations, never touched.

## Phase 3 — Extract vulnerabilities

### 3a. Product IPs → targeted CVE scan (nuclei)

For each identified technology, run **nuclei CVE templates matched to that product** against its IP
group — this is *targeted* CVE matching (a known product + version → its known CVEs), **not** a broad
blast (the `CLAUDE.md` "no broad nuclei scan" rule is about firing all templates at 100k unknown
hosts; this is the opposite — a bounded, tech-matched set). Run it on the VPS:

```bash
# on the VPS (via ssh, see agent_tooling VPS section); per-tech group:
nuclei -l by-tech/grafana.txt -tags grafana,cve -severity medium,high,critical -o out_grafana.txt
# generic/tech-detected coverage across the in-scope set:
nuclei -l ips_all.txt -automatic-scan -severity high,critical -o out_auto.txt
```
Prioritize the CVEs Shodan already flagged in the `vuln` field and the exact product **versions**
from `cpe`. Each nuclei hit is a **candidate** → report it for validation, don't treat it as
confirmed.

### 3b. Non-product IPs → open & analyze

For every IP in `no-product.txt` (no identified product): **first pull its full Shodan record —
`shodan host <ip>`** — for open ports, banners, and the `vulns` (CVE) list, without touching the
target. Then open and analyze it with the `agent-browser` skill — screenshot it, and look for **data
leaks and exposures**: directory
listings, exposed dashboards/admin panels, config/backup files, verbose errors, unauthenticated
APIs, secrets in responses. Anything that leaks data or looks vulnerable is a candidate finding.
This is where the interesting, un-templated bugs live.

## What this agent produces

- `shodan/ips_all.txt` + `shodan/by-tech/<product>.txt` + `shodan/no-product.txt` (classified,
  scope-filtered), and the raw `<org>_shodan.json.gz`.
- A **technology breakdown** (the facet counts) — which also feeds `technology-agent` dispatch when a
  product has a `knowledge-base/technologies/<tech>/` folder.
- **Candidate findings**: nuclei CVE hits (with product+version+CVE) and leak/exposure findings from
  the non-product analysis — handed back to the orchestrator for validation/reporting, never filed
  directly.
