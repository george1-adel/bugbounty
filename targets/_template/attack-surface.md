# <COMPANY> — Attack Surface (ranked)

> **The recon→testing bridge, and the Checkpoint-1 dispatch plan as a table.** What you present to
> the user at Checkpoint 1 *is* this file: which specialist, against which endpoint, in what order.
>
> Rows start life when recon inventories an entrypoint — appended with `rank` and `score` empty.
> An empty rank means **not yet scored**, which is not the same as unimportant.

## One row per `(entrypoint × vuln_class)`

An entrypoint is an entrypoint for *several* classes — an avatar upload is `file-upload` **and**
`ssrf` if it fetches from a URL, because those are two different questions about the same endpoint
(whether the server's *fetch* can be abused, and whether the stored *file* can). Group rows by
entrypoint so an entrypoint's full class coverage reads at a glance.

`vuln_class` must be a class we actually have an agent for — the roster in `.claude/agents/`.
Do not invent a label; if nothing fits, the lead belongs in `hypotheses.md` as prose until it does.

## `properties` — what makes a class *applicable*, not just plausible

The observed facts about the surface: `reflects-input`, `takes-url-param`, `numeric-id-in-path`,
`accepts-xml`, `renders-template`, `upload-multipart`, `state-changing`, `tenant-scoped`,
`redirect-param`, `serialized-blob`, `admin-gated`, `graphql-operation`, `concurrent-safe-unknown`…

**The test for a property is: does it match the Attack Surface section of that class's
`knowledge-base/vulnerabilities/<class>/README.md`?** That section is the authority on what the
class needs to be present. Recon's own tag on a lead ("SSRF suspect") is a starting hypothesis, not
the verdict — a bare `id=` parameter does not become SSRF because someone flagged "a parameter."

A property nobody can point to in a README matches nothing, and a row built on one is a guess.

## `principals` — who has to be logged in for this cell to resolve

Every controlled account or role needed, using the labels from `accounts.md`, or `unauth`.
A missing account stays **named** here and the cell reads `blocked (needs-account)` — that is a
real state, and it is not the same as untested.

## `variants` — the column that stops a cell over-claiming

**Without it, one row claims a whole class on an entrypoint.** `sqli` on `POST /search` tested
against `q` says nothing about `filters[name]` in the JSON body reaching a different query builder,
an XML content-type reaching a different parser, or a `/v1/search` handler still mounted.

List what genuinely needs separate proof, separated by ` · `, **as prose under the row — not as a
table column**, so the ranked tables above stay parseable:

- **an injection class** → each input location: `q · sort · body.filters[name]`
- **a parser-sensitive class** (XXE, deserialization) → each content-type: `json · xml · multipart`
- **any class on a versioned API** → each mounted handler: `/v2 · /v1`
- **an authorization class** → the **relationship**, not the account:
  `user-b → user-a's object · cross-tenant · same-tenant-other-member · former-member ·
  share-recipient → parent`
- **a parameter-bearing surface** → also the pollution shapes in
  `knowledge-base/methodology/parameter_pollution.md`

Leaving it empty is allowed and it is not free: the cell is **coarse**, not complete. Say so rather
than letting a later session read it as covered.

## Scoring signals

Each 1–5. Score the full picture, not the row in isolation.

| signal | question |
|---|---|
| **exposure** | how reachable is it — unauth internet-facing, or three roles deep? |
| **sensitivity** | what does it touch — PII, money, credentials, or a marketing banner? |
| **tech_risk** | does the stack make this class likely (known-weak component, custom auth, old framework)? |
| **dynamism** | how often does it change — a surface that ships weekly regresses |
| **dup_likelihood** | higher = **less** likely already reported. A login form on a 5-year-old program scores low; anything needing two accounts or a chain scores high |
| **linkage** | value from what it connects to — cluster peers in `clusters.md`, a leaked key, a pivot into another host |

`score` is your judgement over those, not an average. `why (source→sink)` must name the actual
path: *"`?next=` is read into a 302 Location without an allowlist"* — not *"redirect parameter."*

## Ranked surface

| rank | entrypoint (host / endpoint / param / flow) | vuln_class | principals | properties | exposure | sensitivity | tech_risk | dynamism | dup_likelihood | linkage | score | why (source→sink) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | | | |

### Variants per row

<!-- rank · entrypoint · class → the variants that need separate proof -->

- <>

## Baseline coverage check

`CLAUDE.md` dispatches a floor of specialists on **every** application with a login and an API,
without waiting for a recon lead. Confirm each is represented above, or say explicitly why the
surface genuinely is not there:

| baseline agent | surface it needs | present in the table? |
|---|---|---|
| `auth-bypass-agent` | the login endpoint | |
| `reset-password-agent` | forgot/reset-password flow | |
| `registration-otp-2fa-bypass-agent` | signup / email verification / OTP / 2FA | |
| `oauth-agent` | SSO, "Login with …", `/authorize`, `/callback` | |
| `idor-agent` | the API object inventory — **launches late**, needs the complete `endpoints.md` + two accounts | |
| `bfla-agent` | role-gated functions — same late-launch prerequisite | |
| `mass-assignment-agent` | any API accepting a JSON object it binds to a model | |
| `tips-agent` | any mapped surface (`knowledge-base/tips/README.md`) | |

## Technology-driven dispatch

> Triggered by recon's fingerprint, not by a vuln-class lead. Each technology with a folder under
> `knowledge-base/technologies/` is a `technology-agent` dispatch — name both the technology and
> its folder in the task.

| technology | version | hosts | `knowledge-base/technologies/<tech>/` exists? | dispatched? |
|---|---|---|---|---|
| | | | | |

## Backend clusters

> Hosts sharing a backend/stack/auth are **one testing unit** — test a representative, not all N.
> Filled by recon; details in `clusters.md`. Rows above should name the cluster they belong to.

- <cluster id · what it implies for the rows above>

## Notes

- <themes, acquisition assets, "these all share the same backend", surfaces deliberately deferred>
