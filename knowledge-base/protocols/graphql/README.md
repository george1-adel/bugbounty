---
name: graphql
description: Testing access control and data exposure over GraphQL — per-operation testing, argument-injection for over-fetching, and per-operation reporting. A shared reference the idor/bfla/injection agents read when the target speaks GraphQL.
---

# GraphQL Testing (shared reference)

GraphQL isn't a vulnerability class of its own here — it's a *transport* the target may use, and
it changes how you test the classes that ride on it (IDOR, BFLA, injection, mass assignment). Any
tester agent that finds the target speaks GraphQL should read this alongside its own class file.

> **Seeded content.** Captured from a practitioner's methodology as a starting set — the
> highest-value GraphQL-specific patterns, not exhaustive. Grow from other sources over time.

## Why GraphQL is different

One endpoint (`/graphql`), many **operations** (queries and mutations). A single URL hides dozens
of distinct functions, each with its own authorization and its own fields. So:

- **Test every operation individually**, not "the endpoint." Enumerate the queries/mutations the
  app uses (from captured traffic and from the JS bundle — see
  `../../reconnaissance/attack_surface_mapping.md`), and replay each one under the **lower-role /
  attacker session** using the replay-and-diff approach in
  [`../../methodology/agent_tooling.md`](../../methodology/agent_tooling.md).
- Operation names usually telegraph what they do (`getUsers`, `listUserConnections`,
  `deleteWorkspace`) — a fast way to spot the high-value ones to test first.

## Argument injection — over-fetching (highest-value GraphQL pattern)

**The data an operation returns is controlled by its *arguments*, not just its name.** The app's
UI sends only the arguments it needs — but the schema often accepts *more*. Send the extra ones
and you may get back data the UI never exposes.

- Pull the operation's *full* argument list from the JS bundle (the app ships more arguments than
  it uses at runtime), then send them all — not just the subset the UI sent.
- Try authorization-relevant arguments explicitly: `isAdmin: true`, `role: "ADMIN"`,
  `includeAll: true`, membership/scope arguments, id arguments pointing at another
  user's/org's object.
- Example shape: the UI sends a query with 5 arguments; the schema accepts 10; sending all 10
  returns extra sensitive fields per node. (A real finding in the source material came exactly
  this way — added arguments, got back data that wasn't in the UI response, and it changed the
  report's severity.)

If an operation returns *some* data but it's thin, that's the signal to go find its full argument
set in the JS and re-send with everything.

## Content-Type gotcha

Some GraphQL endpoints reject a plain `application/json` body and require a specific content type
(e.g. an `application/json`-with-suffix or a vendor GraphQL media type). A malformed content type
comes back 401/403 and *looks* like an authorization control when it's just a bad request. Match
the exact `Content-Type` the app uses before concluding an operation is protected.

## Reporting — one report per operation

Even though every operation shares one URL, **file a separate report for each vulnerable
query/mutation**. Each operation is distinct code with a distinct fix, so each is a separate
finding (and a separate bounty). Do **not** bundle several vulnerable operations into one report
because they share the `/graphql` endpoint. (See `../../methodology/reporting.md`.)

## Validation

- Replay-diff "BYPASSED" on a GraphQL operation is still a heuristic — confirm the returned data
  is the victim's and is genuinely not authorized for the attacker's role, not shared/public data.
- For argument-injection over-fetch, confirm the *extra* fields are actually sensitive and
  actually absent from what the attacker's role is meant to see.

## How the classes map onto GraphQL

- **IDOR** → id-bearing arguments / `node(id:)` on operations (see `../../vulnerabilities/idor/`).
- **BFLA** → role-gated mutations tested with a lower-role session
  (see `../../vulnerabilities/bfla/`).
- **Injection / mass assignment** → argument values and extra arguments as sinks.

---

Supporting files: `payloads/` (argument-injection templates), `scripts/` (a GraphQL
operation-replay harness). Read this file when the target speaks GraphQL, then your own class file.
