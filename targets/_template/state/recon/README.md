# Normalized recon data

One file per surface. These are the **curated extracts** — raw tool output stays on the VPS
(`~/hunt/<company>/raw/`, see `knowledge-base/methodology/agent_tooling.md`); pull back only what
you actually analyze, into `raw/` at the workspace root.

| file | phase | written by |
|---|---|---|
| `root-domains.md` | apex/ownership discovery | orchestrator + `recon-agent` |
| `dns.md` | DNS analysis, CNAME chains, takeover candidates | `recon-agent` |
| `ips-asn.md` | netblocks and what lives on them | `shodan-agent`, `recon-agent` |
| `ports.md` | open ports / services | `shodan-agent` |
| `technologies.md` | one row per live host — the fingerprint | `recon-agent` |
| `components.md` | one row per `(host, component, version)` — the n-day surface | `recon-agent`, `dependency-cve-agent` |
| `js-findings.md` | secrets, routes, internal hosts from JS bundles | `recon-agent` |
| `cloud.md` | buckets, blobs, functions and their observed access | `cloud-storage-agent`, `dorks-agent` |
| `repos.md` | org repos, leaked secrets, `.git` exposure, dork hits | `github-dork-agent`, `dorks-agent` |

Also produced here on large scopes:

- `subdomains.txt` — `subdomain-enum-agent`'s deliverable (wildcard scopes only)
- `liveness.md` — `httpx` classification: the 200 bucket, the non-200 bucket, and the
  cloud-infrastructure bulk that was filtered out
- `batch_NN.txt` — the concrete 100-host batches (`CLAUDE.md` → Large targets)

**`technologies.md` says what stack; `components.md` says which version.** They are different
questions and only the second one turns a published advisory into a target list.

Every row here should also have its atomic fact in `observations.tsv` with its evidence — this
folder is organized for reading, the ledger is organized for querying, and a fact that lives in
only one of them is a fact the other view cannot see.
