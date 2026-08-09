---
name: agent_tooling
description: How this agent performs, without a GUI proxy, the workflows a human hunter runs inside Burp Suite — Autorize, Repeater, Intruder, Turbo Intruder, Sequencer, Param Miner, Collaborator. Read this before any access-control / injection / race / brute-force task.
---

# Agent Tooling — Doing Burp's Job Without Burp

Most published web-hunting methodology (including the source material several of this project's
knowledge files were built from) assumes a human sitting in front of **Burp Suite**, clicking
through Repeater, Autorize, Intruder, Turbo Intruder, Sequencer, Param Miner, and Collaborator.
**This agent cannot drive a GUI.** Burp's interactive extensions are unreachable to it. So every
time a technique says "do X in Burp," translate it to the agent-executable equivalent below —
the *technique* is what matters, not the tool.

Two execution surfaces are available, in order of preference:

1. **Bash + Python/curl** — always available to every tester agent. `python3` in the sandbox has
   `requests`, `httpx`, `bs4`, etc. This is the portable default; when in doubt, script it.
2. **Caido MCP tools** (`mcp__caido__*`) — a proxy the agent *can* drive programmatically (unlike
   Burp's GUI), when the engagement has Caido wired up. `recon-agent` has these; a tester agent
   uses them only if its own `tools:` grants them, otherwise it falls back to Bash+Python. Caido
   also passively captures all `agent-browser` traffic, so the victim's real requests are already
   sitting in its history to pull and replay.

Sessions for "attacker" and "victim" come from `state/session.md` (and, for multi-identity tests,
the multiple accounts captured there — e.g. Gmail `+attacker` / `+victim` addresses). Read them
from there; never hardcode cookies in a script that gets committed.

## Autorize → replay-and-diff script

**What Autorize does:** you browse as the victim; it silently replays each request with the
*attacker's* session and reports Bypassed / Enforced per request.

**Agent equivalent:** capture the victim's requests once, then replay each with the attacker's
session and diff the responses. Fully scriptable:

```python
# replay_diff.py — the Autorize equivalent. Feed it a file of victim requests
# (method, url, body) captured during recon, plus attacker headers from state/session.md.
import requests, json, sys

ATTACKER = {"Cookie": "<attacker cookie from state/session.md>"}   # or Authorization header
requests_file = sys.argv[1]   # one JSON request per line: {"method","url","body","victim_status","victim_len"}

for line in open(requests_file):
    r = json.loads(line)
    resp = requests.request(r["method"], r["url"], headers=ATTACKER,
                            data=r.get("body"), allow_redirects=False)
    same = (resp.status_code == r["victim_status"]
            and abs(len(resp.content) - r["victim_len"]) < 32)   # tune the length tolerance
    verdict = "BYPASSED" if same else ("ENFORCED" if resp.status_code in (401,403) else "CHECK")
    print(f"{verdict}\t{resp.status_code}\t{len(resp.content)}\t{r['method']} {r['url']}")
```

- **BYPASSED** = attacker got the victim's response (same status + near-same length) → candidate.
- **ENFORCED** = 401/403 → correctly denied.
- **CHECK** = neither → look manually (200 but different length can mean "returned *some* data,
  filtered *some*" — worth reading).

Caido variant: `caido_list_requests` to pull the victim's history, then `caido_batch_send` /
`caido_send_request` with the attacker's session, and `caido_diff_responses` to compare — same
logic, driven through MCP instead of `requests`.

**Autorize's known weakness carries over:** a length/status diff is a heuristic, not proof. Treat
BYPASSED as a *candidate* and confirm the returned data is genuinely the victim's and genuinely
sensitive before reporting. Prefer a false "CHECK" you inspect over a missed real bypass.

## Repeater → curl / requests / `caido_send_request`

One-off "send this modified request and look at the response" is just `curl` or a two-line
`requests` call, or `caido_send_request`. Nothing GUI-specific here.

## Intruder / Turbo Intruder (fuzzing, brute force) → ffuf / python / caido_batch_send

- Wordlist/parameter fuzzing → `ffuf` (see the `ffuf` skill for matcher/filter strategy).
- Numeric/ID sweeps (e.g. IDOR ID enumeration) → `ffuf -w <(seq ...)` or a short Python loop.
- Large candidate sets with response-diffing → `caido_batch_send`.

## Turbo Intruder single-packet race → python httpx or caido_race_window_send

Race conditions (the transcript's invite-limit and reactivation bypasses) need many requests to
land in the same tiny window. Two agent-executable ways:

- `caido_race_window_send` — purpose-built for this; hand it the request and a concurrency, it
  fires them in a tight window.
- Python `httpx` with HTTP/2 multiplexing or `asyncio` firing N concurrent requests:

```python
import asyncio, httpx
async def fire(client, req):  return await client.post(req["url"], headers=req["headers"], content=req["body"])
async def main():
    async with httpx.AsyncClient(http2=True) as c:
        rs = await asyncio.gather(*[fire(c, REQ) for _ in range(30)])
        print([r.status_code for r in rs])
asyncio.run(main())
```

Confirm a race with multiple successful outcomes across repeated runs, not one lucky hit.

## Sequencer (token entropy) → entropy script

Collect 20+ tokens (loop the request), then analyze in Python instead of Burp's Sequencer:

```python
# quick structural checks: decode, look for timestamps/sequences/low entropy
import base64
for t in open("tokens.txt"):
    t=t.strip()
    try: print(base64.b64decode(t+"=="))   # readable structure? identity data? timestamp?
    except Exception: print(repr(t))
```

For real entropy estimation, compute Shannon entropy / char-set size over the sample. A 32+ char
CSPRNG token is not brute-forceable; a short/sequential/timestamped one is — corroborate a
"weak" verdict with an actual decode/pattern, never entropy alone.

## Param Miner (hidden parameters) → arjun

`arjun -u <url> -m POST` finds parameters the endpoint silently honors — the same hidden-param
surface Param Miner finds. Directly relevant to the transcript's "add extra GraphQL arguments /
mass-assignment fields" technique.

## Collaborator (OOB) → interactsh

`interactsh-client -v` gives a unique `*.oast.fun` domain and prints inbound DNS/HTTP hits — the
agent-executable OOB oracle for blind SSRF, blind injection, host-header/email link theft, etc.
(Already the standard in this project's SSRF doc.)

## The general rule

Any tool a technique names — reach for the agent-executable equivalent, not the GUI it was
described in. If a workflow genuinely can't be scripted or driven via Caido MCP and truly needs a
human at a GUI (rare), that's a **blocker** to report to the orchestrator (same handling as a
CAPTCHA), not something to fake or skip.
