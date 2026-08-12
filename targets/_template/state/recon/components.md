# <COMPANY> — Component Inventory

> One row per `(host, component, version)`. `technologies.md` says **what stack**; this says
> **which version** — and only the second turns a published advisory into a target list.
>
> This is what `dependency-cve-agent` is dispatched from.

## `precision` is not decoration

- `exact` — from a manifest, a version constant, a source map, a `/version` endpoint
- `bounded` — you narrowed it by behaviour (this feature exists, that fix is absent)
- `unknown` — the component is present and the version is **not** established

A sweep built on a guessed version sends traffic at hosts that were never affected — which wastes
the request budget and, on a program with rate limits, spends goodwill. **Write `unknown` and leave
it.** A row with `precision: unknown` is real data: it means present-but-unversioned, which is not
the same as absent.

| host | component | version | precision | reachable | evidence | confidence | source |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

<!-- precision:  exact | bounded | unknown
     reachable:  yes | no | unknown — present in a bundle is NOT the same as reachable at runtime
     confidence: observed (you saw the version) | reported (a header said so) | inferred (asset hash)
     evidence:   the artifact and where in it — raw/js/app.bundle.js:1, /health, a stack trace
     source:     the agent or file that produced it -->

## `reachable` is the column that decides severity

A vulnerable version present in a bundle but never executed is not exploitable, and a report built
on it is the kind of thing programs close as informative. Establish reachability before a CVE row
becomes a hypothesis — and say `unknown` when you have not.

Most programs also exclude **CVEs without an exploitable PoC** outright; check `SCOPE.md` →
Non-qualifying before spending a dispatch here.

## Not yet inventoried

> Hosts fingerprinted in `technologies.md` but not decomposed into components. Keep this honest: an
> empty inventory for a host is **missing**, not *"no components"*.

- <host — or "none: every live host has been inventoried">

## Vendored / forked

> Components whose version string cannot be trusted because the code was modified. Record them here
> rather than dropping them: they are excluded from version-based reasoning, and they are usually
> the more interesting ones — a fork carries the original's bugs plus whatever the fork added, and
> the upstream fix was never applied.

- <component · host · why the version is unreliable>

## End-of-life / unsupported

> Components past support entirely. Note them, but check the program's non-qualifying list first —
> "outdated software without a working exploit" is excluded almost everywhere.

- <component · version · EOL date · reachable?>
