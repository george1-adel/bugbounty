# <COMPANY> — IPs / ASNs / CIDRs

> Owned netblocks and what lives on them. Mostly `shodan-agent`'s output
> (`knowledge-base/reconnaissance/shodan_recon/`), which pulls in-scope IPs for the org and
> classifies them by technology.
>
> Raw output stays on the VPS (`~/hunt/<company>/raw/asn/`); this is the curated extract.

| ip | cidr | asn | org | cloud | hosts | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## An IP is not automatically in scope

A host on the scope list resolving to an IP does **not** put the IP, its netblock, or its
neighbours in scope. On shared cloud infrastructure the next IP over belongs to someone else
entirely, and scanning it is scanning a stranger. **`SCOPE.md` lists hosts; test hosts.**

Where a program does list netblocks explicitly, say so here and cite the line.

## Origin IPs behind the edge

> An origin reachable directly, bypassing the CDN/WAF, changes what every other test means — the
> edge `403`s that closed off a surface may simply not apply there.

| host | edge ip | suspected origin | how established | confirmed? |
|---|---|---|---|---|
| | | | | |

Be careful with this one: a "leaked origin" is often a *different* service on shared hosting, and
sending target traffic at it is sending traffic at a third party. Confirm the origin actually
serves the target's application (a host-header request returning the target's own content) before
anything else — and only if the host is in scope.

## Cloud vs. owned

> On a large corporate estate most addresses are provider-managed edge, not distinct applications.
> Separating them is what keeps a batch full of real application surface (`CLAUDE.md` → Large
> targets: recon filters the cloud bulk **after** sweeping it for dangling CNAMEs).

| classification | count | notes |
|---|---|---|
| CDN / edge | | |
| cloud-provider managed | | |
| owned / colocated | | |

## Non-web services

> Anything listening that is not HTTP. Cross-reference `ports.md`. These are frequently out of a
> web program's scope entirely — check `SCOPE.md` before treating any of it as a target.

- <ip · service · in scope?>
