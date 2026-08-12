# <host> — Endpoint Inventory

> App-specific endpoints, **including the ones only reachable while authenticated** — which is the
> half a crawler never sees and where the access-control bugs live.
>
> Same columns as `state/attack-surface/endpoints.md`, so both read the same way. Endpoints that
> matter beyond this one app get promoted there.

| url | method | params | auth_required | content_type | function | interesting_why | source |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

`function` — the label that decides dispatch: `profile`, `checkout`, `admin`, `upload`, `search`,
`export`, `webhook`, `integration`, `auth`… `CLAUDE.md` treats these labels as the dispatch map.

`interesting_why` — if you cannot say why a row is interesting, it belongs in the raw URL list, not
here.

`source` — how it was found: `browser`, `js-bundle`, `openapi`, `fuzz-agent`, `wayback`,
`virustotal-exposure-agent`, `dorks-agent`.

## Authenticated-only endpoints

> Called out separately because they are the reason this file exists. Each one is a cell that
> `idor-agent` / `bfla-agent` must cover from **two** principals.

| url | method | which role reaches it | object it names |
|---|---|---|---|
| | | | |

## Undocumented / discovered

> Routes that appear in no spec and no UI — recovered from a JS bundle, an exposed OpenAPI file,
> `fuzz-agent`, or an archived URL. Historically the highest-yield rows in this file: nobody
> designed a guard for a route they forgot exists.

| url | how it was found | reachable? | notes |
|---|---|---|---|
| | | | |
