# <COMPANY> — Technology Fingerprints

> One row per live host. This is the **trigger for technology dispatch**: a technology with a folder
> under `knowledge-base/technologies/` means a `technology-agent` dispatch, naming both the
> technology and its folder (`CLAUDE.md` → Technology-based dispatch).
>
> Also feeds `clusters.md` (shared signals) and the `tech_risk` column in `attack-surface.md`.
> Raw HTTP output: VPS `~/hunt/<company>/raw/http/`.

| host | server | framework | language | cdn / waf | cms | notable_libs | source |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

`source` — how it was established: `header`, `cookie-name`, `error-page`, `favicon-hash`,
`js-bundle`, `path-behaviour`, `wappalyzer`. A header is the weakest of these and is routinely
wrong or spoofed.

## Technologies with a knowledge folder

| technology | version | hosts | folder | dispatched? |
|---|---|---|---|---|
| | | | `knowledge-base/technologies/<tech>/` | |

## Technologies without a knowledge folder

> Still worth surfacing to the user. `technology-agent` can confirm the version and correlate public
> CVEs, and will report back that the technology needs a knowledge file — but do not expect deep
> tech-specific testing until one exists (a copy of `knowledge-base/technologies/TEMPLATE/`).

| technology | version | hosts | worth a folder? |
|---|---|---|---|
| | | | |

## Edge / WAF behaviour

> What sits in front of the origin, and **what it does when it blocks**. This decides whether a
> negative result downstream is a real negative or an edge artifact — and a tester that does not
> know the difference reports "not vulnerable" about a request that never reached the application.

| host(s) | edge / WAF | blocked-request signature | reached the origin? |
|---|---|---|---|
| | | <status, body, headers, timing> | |

- **Never characterize a WAF by trying to evade it** unless the engagement explicitly authorizes it
  and the program permits it. Characterizing *what it blocks* is recon; defeating it is not, and on
  most programs evasion is out of bounds.
- An edge `403` returned uniformly across a whole host cluster is usually **geo or IP reputation**,
  not a finding. Record it in `COVERAGE.md` → Known constraints so a later session does not spend a
  dispatch rediscovering it.

## Custom / in-house components

> Anything that is clearly not off-the-shelf — a bespoke plugin, an internal framework, a
> hand-rolled auth layer. **These are where the findable bugs are.** Public software has been
> tested by everyone; a custom WordPress plugin or an in-house API gateway has been tested by
> nobody but its authors.

- <component · host(s) · what it does · why it looks custom>
