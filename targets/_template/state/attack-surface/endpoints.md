# <COMPANY> — Endpoint Inventory

> **`recon-agent`'s central deliverable, and the orchestrator's primary raw material for
> Checkpoint 1.** The deduped master inventory across every in-scope asset, **organized by
> function** — profile, checkout, admin, upload, auth, search, export, webhook, integration.
>
> **The function labels *are* the dispatch map** (`CLAUDE.md`). "Change profile photo" points at
> `file-upload-agent`, and at `ssrf-agent` too if it fetches from a URL. "Checkout" points at
> `business-logic-agent`. Specialists are dispatched against the concrete endpoints listed under a
> function, never against a bare path.
>
> Also fed by `fuzz-agent`, `dorks-agent`, `virustotal-exposure-agent`, and
> `github-dork-agent` as their URL hits come in.

## Columns

| column | meaning |
|---|---|
| `url` | full URL, with the host — this file spans assets |
| `method` | verb(s) the endpoint answers. Test the others too: a `GET`-only guard is common |
| `params` | every parameter seen, query and body. Name them; `?…` is not an entry |
| `auth_required` | `unauth` · `session` · `role:<name>` · `unknown` — observed, not assumed |
| `content_type` | what it accepts. A second accepted type usually means a second parser |
| `function` | the dispatch label |
| `interesting_why` | why it is here. If you cannot say, it belongs in the raw URL list |
| `source` | `browser` · `js-bundle` · `openapi` · `fuzz-agent` · `wayback` · `dorks-agent` · `vt` |

---

## `auth` — login, session, registration, recovery

> Baseline dispatch regardless of what is found here: `auth-bypass-agent` (the login itself),
> `reset-password-agent` (recovery), `registration-otp-2fa-bypass-agent` (signup / OTP / 2FA),
> `oauth-agent` (any SSO hop).

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `profile` — the user's own objects

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `admin` — role-gated functions

> Every row here is a `bfla-agent` cell, and a 403 is not the end of it —
> `knowledge-base/methodology/403_401_bypass.md`.

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `upload` — file and media intake

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `checkout` / value-bearing

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `webhook` / `integration` — inbound callbacks and third-party hops

> Inbound webhooks are worth checking for missing authentication before anything else: the sibling
> endpoints usually reveal what the guarded ones look like.

| url | method | params | auth_required | content_type | interesting_why | source |
|---|---|---|---|---|---|---|
| | | | | | | |

## `<other functions>`

<!-- add a section per function actually present — search, export, notifications, support, … -->

---

## API surfaces

| base path | transport | spec exposed? | auth | notes |
|---|---|---|---|---|
| | REST / GraphQL / SOAP | | | |

- An exposed OpenAPI/Swagger/WSDL document is an **inventory handed to you** — enumerate every
  operation from it, including the ones the UI never calls.
- GraphQL is a **transport, not a class**: confirm it (`query{__typename}`), record the operation
  shapes, then dispatch class testers per `CLAUDE.md`
  (`knowledge-base/protocols/graphql/README.md`).
- API-specific technique reference: `knowledge-base/protocols/api/README.md`.

## Object identifiers

> What decides how far an `idor-agent` dispatch can actually go.

| endpoint family | id shape | guessable? | scoped to | notes |
|---|---|---|---|---|
| | int / uuid / slug / composite | | user / tenant / global | |

## Parameters worth their own attention

> Parameters whose *shape* matches a class's Attack Surface section, listed once so they are not
> lost inside the tables. Cross-reference `knowledge-base/methodology/parameter_pollution.md`.

| parameter | where it appears | shape | candidate class |
|---|---|---|---|
| | | url-bearing / path-bearing / redirect / template / serialized / id | |

## Not inventoried

> Hosts that are live but whose endpoints have not been collected. Keep this honest: an empty
> section for a host means **missing**, not *"no endpoints"* — and a later session cannot tell the
> difference unless you say so.

- <host — or "none: every live in-scope host has been inventoried">
