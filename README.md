# Bug Bounty Orchestrator

A Strix-inspired multi-agent bug bounty assessment system built for Claude Code. Start a Claude
Code session with this directory as your working directory and describe a target — `CLAUDE.md`
takes it from there. See `CLAUDE.md` for how the whole system actually works; this file is just
setup.

## Prerequisites

- **`agent-browser`** — real-browser automation used for logging in, self-registering test
  accounts, and CAPTCHA/bot-check handoff. Not bundled with Claude Code; install it yourself:
  ```bash
  npm install -g agent-browser
  agent-browser doctor --offline --quick   # sanity check
  ```
  Needs a Chrome/Chromium binary on the machine (the doctor check tells you if one's missing).
- **Python 3** — for `scripts/gmail_otp.py` (stdlib only, no extra packages needed).
- **Caido** (optional but recommended) — if the `mcp__caido__*` tools are configured, agent
  traffic (including `agent-browser`'s, which auto-proxies through it) gets captured centrally,
  matching how Strix's shared-proxy design works. Not required for the system to function.

## One-time local setup

- `state/gmail_credentials.md` — fill in `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` (a Gmail App
  Password, from Google Account → Security → 2-Step Verification → App passwords — requires 2FA
  already on). Used for retrieving OTP/verification emails during self-registration flows.
  Gitignored; never committed. Use Gmail's `+` addressing
  (`youraddress+attacker@gmail.com`, `youraddress+victim@gmail.com`, ...) to get distinct-looking
  accounts that all land in the one inbox — useful for IDOR/BFLA testing that needs two identities.

Everything else (`scope/SCOPE.md`, `state/session.md`, `state/browser_auth.json`) gets created or
populated automatically as an engagement runs.

## What you will never see this system do

- Test anything outside `scope/SCOPE.md`
- Solve or bypass a CAPTCHA/bot-check — it stops and asks you to complete that one step by hand
  instead (see `CLAUDE.md` → "Handling a reported blocker")
- File a vulnerability report without independent validation first
