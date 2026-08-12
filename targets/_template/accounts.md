# <COMPANY> — Test Accounts / Principals

> Authenticated recon and every authorization class need **controlled principals**. A row counts as
> usable only when `status = ready` and its credential reference actually resolves. A role name and
> a planned email address are not an account.
>
> **`idor-agent` and `bfla-agent` cannot start without two ready accounts and two live sessions.**
> `CLAUDE.md` requires that be true *before* dispatch — get the second identity set up first
> (self-registration via `recon-agent`, or ask the user). Testing halfway and discovering you
> cannot prove anything wastes the run.

## Credential handling

- Live cookies/tokens belong in `state/session.md` (gitignored, this workspace only) — **never** in
  a report, a PoC, an artifact, or a log. Reference them by label from here.
- Prefer a pointer (`env:<VAR>`, `password-manager:<item>`) over a pasted secret.
- **Never place credentials on the VPS** unless a specific authorized task requires it.
- Gmail `+` addressing gives distinct-looking accounts in one inbox
  (`you+attacker@gmail.com` / `you+victim@gmail.com`) — the standard way to get the two identities.
  OTP retrieval: `scripts/gmail_otp.py`, credentials in
  `/home/OFFA/bugbounty/state/gmail_credentials.md`.
- Where the program mandates an alias for forms (`*@wearehackerone.com`, `*@yeswehack.ninja`), that
  alias is a **rule of engagement** — see `SCOPE.md`.

## Registration policy

- **Policy:** <self-register allowed | accounts provided by program | none | unknown>
- **Verification required:** <email link / OTP / none>
- **Gated by CAPTCHA / bot-check:** <yes/no> — if yes, this is a **blocker**, not a task. Never
  instruct an agent to solve or bypass one; hand the single human click back to the user
  (`CLAUDE.md` → "Handling a reported blocker") and record it in `COVERAGE.md`.
- **Consequence:** <exactly which testing is possible or blocked by the above>

## Accounts

`status` = pending | ready | expired | unavailable

| label | role | username / email | credential_ref | tenant / org | status | notes |
|---|---|---|---|---|---|---|
| user-a | standard | | | | pending | primary controlled account (`+attacker`) |
| user-b | standard | | | | pending | second identity for authorization diffs (`+victim`) |
| user-c | standard | | | | unavailable | **different org** — for the cross-tenant pass |
| admin | elevated | | | | unavailable | only when explicitly provided or lawfully self-created |

> **`user-c` is not optional on a multi-tenant target.** Same-org role pairs miss the highest-yield
> IDOR pattern: a backend that checks *"is the requester an admin?"* and skips *"an admin **of the
> owning org**?"*. That needs an account in a genuinely separate org.

## How to authenticate

- **Login URL:** <>
- **Auth mechanism:** <cookie / bearer JWT / OAuth / other>
- **Session capture:** <`agent-browser state save` → `state/browser_auth.json`, or the exact command>
- **Session lifetime / refresh:** <how long it lasts, what refreshes it, what invalidates it>
- **Re-capture procedure:** <what a later session runs when the stored session has expired>

## MFA

- **Enabled:** <yes/no>   **Mechanism:** <TOTP / SMS / email OTP>
- **Automation path:** <how OTP is retrieved for this target, or "manual — user in the loop">
- **Backup codes:** <stored where, or none>

## Session status

> Checked at the start of a session that needs auth. An expired session presents as a false
> negative in every downstream test — a tester reporting "endpoint returns 401, not vulnerable" on
> a dead session has tested nothing.

| label | session valid as of | where | verified how |
|---|---|---|---|
| | | `state/session.md` | |
