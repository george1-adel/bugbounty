# <COMPANY> — DNS Analysis

> A **reasoning** file, not a flat list: notable records, CNAME chains, takeover candidates, email
> posture, and what the name shapes tell you about the estate. Raw resolution output stays on the
> VPS (`~/hunt/<company>/raw/dns/`).

## Summary

- **Resolved:** <n> of <n> discovered
- **With CNAMEs:** <n>
- **Takeover candidates:** <n> — <which filter produced them, **and what that filter is blind to**>

## Notable records

| host | record | value | chain | takeover_candidate | notes | source |
|---|---|---|---|---|---|---|
| | | | | | | |

A takeover candidate is a lead for the orchestrator to raise, and only if the host is **in scope** —
`SCOPE.md` first. Programs commonly pay a flat rate for these and require a full PoC; a dangling
CNAME with no claim demonstrated is usually non-qualifying.

## Surface shape — name buckets

> What the naming tells you about where the interesting hosts are. `dev`/`stg`/`qa` buckets carry
> weaker guards; `api`/`admin`/`login`/`vpn`/`oauth` carry the auth surface. A bucket with one
> member is worth more attention than a bucket with forty.

| bucket | count | hosts of note |
|---|---|---|
| corp / internal | | |
| dev / stg / qa / test | | |
| api | | |
| admin / back-office | | |
| login / auth / sso / oauth | | |
| vpn / remote | | |
| other | | |

**Gaps are leads.** If `stg-api` and `stg-web` exist but `stg-admin` does not resolve, that is a
name worth trying — the pattern says it should be there.

## CNAME chains worth following

> A chain that leaves the target's own infrastructure is where both takeover and third-party
> exposure live. Record where each one ends up.

- <host → chain → terminus · who controls the terminus>

## Email auth

- **SPF:** <>   **DKIM:** <>   **DMARC:** <policy>

> Note the posture; do **not** file it. Email records are on almost every program's non-qualifying
> list. It matters here only as context for a *different* finding — e.g. a reset flow whose sender
> domain can be spoofed.

## Wildcard DNS

- **Wildcard present:** <yes/no — and at which apex>

If a wildcard resolves, brute-forced subdomain results are worthless until they are filtered
against it. Record how that filtering was done, or the whole host list downstream is suspect.
