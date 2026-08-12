# <COMPANY> — Profile / Brain

> Prose you reason over, not a data dump. Tag every line **FACT** / **HYPOTHESIS** / **ASSUMPTION**,
> and say what makes it a fact.
>
> Promote architecturally significant discoveries here as you learn them, so a future session
> understands the target without re-deriving it. `observations.tsv` holds atomic facts about
> individual hosts; **this holds what those facts add up to.**

## Organization

- **Company:** <name>
- **Business:** <what they actually do — this is what business-logic bugs are built from>
- **Owned brands / acquisitions / regional entities:** <list>  [HYPOTHESIS until confirmed]
  — a top source of assets nobody else looked at, **but** an owned domain is not an in-scope
  domain. Ownership and authorization are different questions; `SCOPE.md` answers the second.

## Architecture

> Built up over recon. Each line carries how you know it — a header is weaker evidence than a
> source map, and a guess dressed as a fact sends the wrong specialist.

- **Frontend:** <SPA framework / server-rendered / mobile>  [FACT: source]
- **Backend:** <language / framework>  [HYPOTHESIS: from headers]
- **APIs:** <REST / GraphQL / SOAP / gRPC — base paths>
  — GraphQL is a **transport, not a class**: see `knowledge-base/protocols/graphql/README.md` and
  dispatch class testers at its operations (`CLAUDE.md`)
- **Auth model:** <session cookie / JWT / OAuth / SSO provider>
- **Session handling:** <where the token lives, lifetime, refresh, what logout actually revokes>
- **Infra / hosting:** <cloud provider, CDN, WAF — and what the WAF does on a blocked request>
- **Multi-tenancy:** <yes/no · how tenants are separated · is the tenant id client-supplied?>
- **Roles:** <the role ladder — feeds the adjacent-role-pair strategy in `CLAUDE.md`>

## Role × permission matrix

> Recon's deliverable for access-control dispatch. `bfla-agent` and `idor-agent` are scoped from
> this: **adjacent** role pairs (owner↔admin, then admin↔member), not every-vs-every — that bounds
> the surface *and* catches the common bug where the backend denies the lowest role but forgets a
> middle one.

| role | how obtained | can see | can do | tenant-bound? |
|---|---|---|---|---|
| | | | | |

## Patterns — what you learned about how THEY build

> **This section is why a three-week engagement beats a three-day one.** A generalisation about the
> estate is the only kind of conclusion that makes the *next* session smarter — everything else is
> a lookup.

| pattern | evidence | first seen | last confirmed | what it predicts |
|---|---|---|---|---|
<!-- example row (not data):
| <staging always under `stg-*`, same auth as prod> | <12/14 hosts> | <date> | <date> | <where to look for hosts you have not found> |
-->

### Exceptions — the interesting part

> A host that **breaks** a pattern is a lead, not noise. When a pattern holds for 20 hosts and
> fails for one, that one is where the assumption behind the pattern was never applied.

- <host · which pattern it breaks · why that is worth testing>

### Retired patterns

> A pattern that stopped being true is still knowledge — "they moved staging off `stg-*` in August"
> explains a whole class of stale findings. Record when and why rather than deleting it.

- <pattern · held until <date> · what replaced it>

## What testing taught us

> Not results — **lessons**. `tested.md` records that a probe happened; this records what you
> understood afterwards. A rejected hypothesis that sharpened the next one belongs here.

- <e.g. "IDOR on /orders is framework-guarded and the guard is global — so the whole object-ref
  family is low-yield on this stack. That ruled out 6 candidate endpoints, not 1.">

## Key observations

- <notable things that shape where bugs likely are>

## Interesting leads

> Specific things worth a deep dive. Each one that survives scrutiny becomes a row in
> `hypotheses.md` with a class from the roster in `.claude/agents/`.

- <lead>

## Known / likely already reported

> What the program has almost certainly already received — steer around these for novelty. A
> program with 100+ resolved reports has had its login page tested by everyone; the value is in
> what needs an account, a second identity, or a chain to reach.

- <class / surface · why you think it is taken>
