# <COMPANY> — JS Findings

> Secrets, routes, endpoints, and internal hosts pulled out of JavaScript bundles. Frequently the
> highest-yield recon file on a modern target: the SPA bundle contains the **whole** route table,
> including the admin routes the current role never renders.
>
> Raw bundles: VPS `~/hunt/<company>/raw/js/`.

`finding_type` = `api-endpoint` | `secret` | `token` | `internal-host` | `cloud-key` | `comment` |
`route` | `source-map`

| js_url | finding_type | value | severity_hint | verified | source |
|---|---|---|---|---|---|
| | | | | | |

## Redact the value

Keep only enough to prove it — a prefix and a length — and point to the artifact for the rest.
A live credential pasted into this file gets copied into a report, a PoC, and eventually into the
program's ticket system. **Never** paste a working secret here.

## `verified` is the column that separates a finding from a string

A key in a bundle is not a vulnerability. What matters is:

1. **Is it live?** — established with the *least* privileged, non-destructive call that answers the
   question, and only when the key's service is in scope.
2. **What does it reach?** — a key scoped to public product images is not a key scoped to customer
   records.
3. **Is it meant to be public?** — Maps, Firebase config, analytics, and Algolia search keys are
   *designed* to ship client-side and are on nearly every program's non-qualifying list
   (`SCOPE.md`). Filing one is noise.

`verified` = `not-checked` | `live` | `dead` | `public-by-design`

## Routes recovered from the bundle

> The route table as the client knows it, including routes the current role cannot see. Each one
> that the API answers is a `bfla-agent` cell.

| route | in the UI for our role? | API endpoint behind it | reachable? |
|---|---|---|---|
| | | | |

## Source maps

> A reachable `.map` file hands you the original source. That is a different quality of recon than
> reading minified output — internal comments, unminified names, sometimes whole modules that were
> never meant to ship.

| bundle | `.map` reachable? | what it exposed |
|---|---|---|
| | | |

## Internal hosts referenced

> Hostnames the bundle knows about that are not publicly resolvable, or not on the scope list.
> Record them as intelligence about the estate — **do not probe anything not in `SCOPE.md`.**

- <host · where referenced · resolvable? · in scope?>
