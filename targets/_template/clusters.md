# <COMPANY> — Backend Clusters

> Hosts that share a backend, stack, or auth are **one testing unit**: test a **representative**,
> not all N. On a large scope this is what makes a 100-host batch affordable — twelve hosts behind
> one codebase are one dispatch, not twelve.
>
> Written by `recon-agent`. `attack-surface.md` rows should name the cluster they belong to.

## Clusters

| cluster_id | members (hosts) | shared signals | representative | linked facts | notes |
|---|---|---|---|---|---|
| | | | | | |

`shared signals` — what actually establishes they are one thing: identical `Server`/framework
headers, the same favicon hash, the same TLS certificate or SAN set, the same error page, the same
session cookie name and domain, the same JS bundle hash, the same 404 body.

`representative` — the host you will actually test. Pick the one with the most surface or the
weakest edge protection, not the first alphabetically.

## Where clustering is a trap

**A shared stack is not a shared authorization boundary.** Two hosts on one codebase can still have
different tenants, different roles, and different data — so an access-control result on the
representative does **not** carry to its peers. Cluster for *injection, tech, and framework*
classes; re-test authorization per host.

Record any host you cluster but intend to test separately anyway, and why:

- <host · cluster · why it still needs its own pass>

## Outliers — the interesting part

> A host that *should* be in a cluster and is not — same naming, same purpose, different stack or
> different auth — is a lead. It is usually older, migrated, or forgotten, and the guard the rest
> of the estate has was never applied to it.

- <host · which cluster it resembles · how it differs · why that is worth testing>

## Notes

- <what the clustering implies: shared auth, one tenant model behind many names, an acquisition
  that was never migrated, an edge that protects some members and not others>
