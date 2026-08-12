# <COMPANY> — Repos / Secrets

> Org repositories, leaked credentials, exposed `.git` directories, and dork hits. Written by
> `github-dork-agent` (`knowledge-base/reconnaissance/github_dorking/`) and `dorks-agent`
> (`knowledge-base/reconnaissance/dorking/`).

`finding_type` = `secret` | `token` | `cloud-key` | `.git-exposure` | `internal-host` |
`oss-component` | `dork-hit`

| repo / source | org | visibility | finding_type | value (redacted) | verified | notes |
|---|---|---|---|---|---|---|
| | | | | | | |

**Secrets are redacted here and pointered** to an artifact under `raw/`. Never paste a live
credential into the knowledge base — it propagates from here into reports and tickets.

## The three questions that decide whether a leak is reportable

A secret in a public repository is only a finding when all three hold. `github-dork-agent`
establishes them before reporting, and the row is not a candidate until it does:

1. **Ownership** — is the repo or the committer actually the target's? A third-party contractor's
   repo containing the target's key is a real leak; a random fork that mentions the company is not.
   Most programs explicitly exclude **third-party-sourced secrets**.
2. **Freshness** — is the credential current? A key rotated two years ago is a history artifact.
   Check the commit date *and* whether the value still works.
3. **Impact in scope** — does the credential reach an **in-scope** asset? A key that opens a
   third-party SaaS the target uses is usually out-of-scope-impact and non-qualifying
   (`SCOPE.md`).

| finding | owned? | fresh? | reaches in-scope? | reportable? |
|---|---|---|---|---|
| | | | | |

## Validating a credential without crossing a line

Use the **least** privileged call that answers "is this live?" — a whoami / token-info /
list-self endpoint. Never a call that reads customer data, and never a write. If the only way to
prove a key works is to use it against production data, stop and ask.

## `.git` and other exposed VCS

| host | path | exposed | what was recoverable |
|---|---|---|---|
| | `/.git/` `/.svn/` `/.hg/` | | |

An exposed `.git` usually means full source recovery, which converts a black-box engagement into a
white-box one for that host — and lets `reporter-agent` include an inline fix. Record what was
actually recovered, not what could be.

## Organization repositories

| org / user | repos | public | notes |
|---|---|---|---|
| | | | |

## Dork hits

> URL hits fold into `state/attack-surface/endpoints.md`; only the leak-shaped hits stay here.

| query category | hit | what it exposed | routed to |
|---|---|---|---|
| | | | |
