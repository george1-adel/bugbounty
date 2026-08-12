# <host> — Application Map

> Copy this `_host-template/` folder to `applications/<host>/` when you deep-map an application.
>
> A **main application** is one with a real login and app-specific business logic — not a marketing
> or edge host. `CLAUDE.md` requires main applications be worked **one at a time**, end to end, with
> a checkpoint between each: each has its own auth, session, roles, and logic, and juggling several
> dilutes all of them.
>
> Written by `recon-agent`, driving a real browser (`agent-browser` / `mcp__playwright`) — a crawler
> does not see what a logged-in user sees. Map **per role**.

## What the app does

- <the business function, in plain words — this is what business-logic bugs are built from>
- <what a user comes here to accomplish>

## Roles / principals

| role | how obtained | can see | can do |
|---|---|---|---|
| | | | |

Cross-check against `accounts.md`: a role listed here without a `ready` account is a **blocked**
cell everywhere downstream, not an untested one.

## Trust boundaries

> Where user-controlled data crosses into a privileged context, and where one tenant ends and the
> next begins. Every one of these is an access-control dispatch.

- **Tenant separation:** <how — and is the tenant id ever client-supplied?>
- **Admin split:** <separate host, separate path, or the same app with a role flag?>
- **Server-side vs client-side enforcement:** <what does the UI hide that the API still answers?>
- **Data crossing into another user's view:** <shares, invites, exports, notifications>

## Auth flow

- **Login:** <endpoint → what is issued → where it is stored>
- **Session:** <cookie name / token type · lifetime · refresh mechanism>
- **Logout:** <what it actually revokes server-side — often nothing, which is its own finding>
- **MFA:** <mechanism · enforced where · can it be skipped>
- **SSO / OAuth hops:** <provider · `/authorize` · `/callback` · scopes>
  → dispatch `oauth-agent` (`knowledge-base/vulnerabilities/oauth/`)
- **Password reset:** <flow · token shape · lifetime>
  → dispatch `reset-password-agent`

## Features / user journeys

| feature | entrypoint | state-changing? | roles | notes |
|---|---|---|---|---|
| | | | | |

State-changing features become rows in `user-flows.md`; that file is where the business-logic
analysis actually happens.

## API surface behind the UI

> What the browser actually calls. This is the real attack surface — the HTML is a client for it.

- **Base paths:** <>
- **Transport:** <REST / GraphQL / SOAP> — GraphQL is a transport, not a class
  (`knowledge-base/protocols/graphql/README.md`)
- **Object identifiers:** <sequential int / UUID / slug / composite> — guessability decides how far
  an `idor-agent` dispatch can go
- **Auth on the API:** <same session, or a separate bearer token?>

## Technology

| layer | technology | version | evidence | `knowledge-base/technologies/<tech>/`? |
|---|---|---|---|---|
| | | | | |

## Open questions

> What could not be determined without an account, a role, or more access. Each one is either a
> blocker for `COVERAGE.md` or a precondition row in `hypotheses.md`.

- <>
