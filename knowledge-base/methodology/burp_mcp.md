---
name: burp_mcp
description: How to drive Burp Suite programmatically via the Burp MCP Server (mcp__burp__*) — tool inventory, when to use it instead of curl, how to make all agent traffic visible in Proxy history, and the one-Repeater-tab-per-finding reporting rule.
---

# Burp MCP — Driving Burp From an Agent

Burp's **MCP Server** extension (PortSwigger, BApp `mcp-server`, v1.3.0+) exposes Burp's engine
over MCP, so an agent can send requests through Burp, read Proxy history, mint Collaborator
payloads, and drop a request into Repeater — all without touching the GUI. This closes most of the
gap that `agent_tooling.md` was written to work around.

**The human stays in the loop by design.** Everything an agent sends via Burp lands in Burp's
Logger/Proxy history, so the user can open Burp mid-hunt and watch exactly what the agents did,
replay it, and pivot manually. That's the whole point of routing through Burp instead of raw curl.

## Connection

Project-scoped in `.mcp.json` at the repo root:

```json
{ "mcpServers": { "burp": { "type": "sse", "url": "http://127.0.0.1:9876/" } } }
```

The SSE endpoint is the server **root** (`/`) — `/sse` returns 404. The extension's bundled stdio
proxy takes `--sse-url` pointing at the same base URL; Claude Code speaks SSE natively, so the proxy
jar isn't needed here.

Burp must be **running with the MCP tab enabled** (host `127.0.0.1`, port `9876`). If MCP tools
error with a connection refusal, Burp is closed or the toggle is off — that's a blocker to surface
to the user, not a reason to silently fall back to curl for the whole task.

## Tool inventory (`mcp__burp__*`)

**Sending traffic**
- `send_http1_request` / `send_http2_request` — the Repeater equivalent. Full control over the raw
  request line, headers, and body. This is the default way to send a one-off probe.
- `create_repeater_tab` / `create_repeater_tab_http2` — puts a request into a **Repeater tab
  without sending it**. Zero traffic; the human clicks Send. This is the reporting primitive (below).
- `send_to_intruder` — stages a request in Intruder for the human to configure and run.

**Reading what happened**
- `get_proxy_http_history` / `get_proxy_http_history_regex` — everything the browser (or any
  proxied tool) sent. The regex variant is how you find *your* request among thousands.
- `get_proxy_websocket_history` / `..._regex`
- `get_organizer_items` / `get_organizer_items_regex` — items saved to Burp's Organizer.
- `get_scanner_issues` — Burp Pro's scanner findings. **Treat these as leads, never as findings**;
  they go through `validator-agent` like anything else.

**Out-of-band (Collaborator)**
- `generate_collaborator_payload` — a fresh Collaborator domain for OOB detection.
- `get_collaborator_interactions` — poll it for DNS/HTTP hits.

This replaces the `interactsh-client`-on-the-VPS workflow for **low-volume** OOB checks (blind SSRF,
blind XXE, blind RCE, SSTI callbacks). It runs from the local Burp, so keep the request volume low
and push anything mass-scale back to the VPS + interactsh.

**Utilities** — `url_encode`, `url_decode`, `base64_encode`, `base64_decode`,
`generate_random_string` (canaries), `get_active_editor_contents` / `set_active_editor_contents`
(the message editor the user currently has focused), `set_proxy_intercept_state`,
`set_task_execution_engine_state`, `output_user_options` / `output_project_options` /
`set_user_options` / `set_project_options`.

**Never touch** `set_proxy_intercept_state` (enabling intercept silently freezes the user's
browsing), `set_task_execution_engine_state`, or the `set_*_options` config writers unless the
orchestrator's task explicitly asks for it. They mutate the human's working environment.

## When Burp MCP, when curl, when the VPS

| Volume | Where it runs | Why |
|---|---|---|
| A handful of precise requests (Repeater-style probing, PoC confirmation, diffing 2–3 responses) | **Burp MCP** | Visible to the human, exact raw-request control, Collaborator on tap |
| Tens of requests with scripted logic (replay-and-diff, small parameter sweeps) | Bash/Python **through the Burp proxy** (see below) | Scriptable *and* still visible in Proxy history |
| Hundreds-plus (fuzzing, brute-force, mass probing, race windows, wordlists) | **VPS**, not through Burp | The local link is metered and Burp's UI chokes on the history — `agent_tooling.md`'s VPS rule still governs, and it wins over this file |

Do **not** funnel `ffuf`/`nuclei`/`puredns` output through the local Burp. The VPS rule in
`agent_tooling.md` is unchanged by MCP being available.

## Making scripted traffic visible too

`send_http1_request` shows up in Burp's **Logger**, not Proxy history. To get scripted `curl`/
`python` traffic into **Proxy history** where the user expects to browse it, route it through the
proxy listener explicitly:

```bash
curl -sk -x http://127.0.0.1:8080 'https://target/api/orders/1' -H "Cookie: $SESSION"
```

```python
import requests
P = {"http": "http://127.0.0.1:8080", "https": "http://127.0.0.1:8080"}
requests.get(url, headers=h, proxies=P, verify=False)   # verify=False: Burp's CA isn't trusted here
```

`-k` / `verify=False` is what makes this work without installing Burp's CA into the system store.
Only do this for **low-volume, local** scripts; the VPS never proxies back to the local Burp.

## Approvals — OFF by default; turn them ON

MCP Server can gate tool calls behind confirmation dialogs (`requireHttpRequestApproval`,
`requireDataAccessApproval`, with an **auto-approve targets** allowlist). **Verified empirically:
these are OFF out of the box** — a `send_http1_request` to an arbitrary host went straight out with
no prompt. So by default *nothing in Burp constrains where an agent can send traffic*; the only
scope enforcement is `SCOPE.md` and the orchestrator's dispatch discipline.

At the start of an engagement the user should, in Burp's **MCP tab → Advanced options**:

1. **Enable** "require approval for HTTP requests" (and data access).
2. Add the engagement's in-scope hosts — **and only those** — to **auto-approve targets**.

That combination is what makes Burp a second, independent enforcement of `SCOPE.md`: in-scope hosts
flow without friction, anything else stops on a deliberate human click. Enabling approval *without*
populating the allowlist is the worst of both — an agent firing 20 probes hangs on 20 manual clicks.

If the user declines to enable it, that's their call — but note in the engagement's `COVERAGE.md`
that Burp is not enforcing scope, so `SCOPE.md` is the sole control.

## The PoC request is the deliverable — carry it through the whole chain

Everything else in this file is convenience. **This part is the point.** A finding is only worth
something if the user can reproduce it with one click, so the *exact* request that demonstrates it
has to survive the whole pipeline intact:

```
tester            sends the PoC via send_http1_request  →  visible in Burp Logger
   ↓ returns it as a raw HTTP request block + hostname/port/https
orchestrator      passes that block through unchanged (never paraphrases it)
   ↓
validator-agent   re-sends the SAME block via Burp to reproduce independently
   ↓ returns the confirmed block
reporter-agent    create_repeater_tab(block)  →  a staged tab, zero traffic
   ↓
report file       the same block, inline, as text evidence
```

**Rules that make it hold:**
- The PoC goes out through **Burp**, never raw `curl` — otherwise it never appears in the GUI and
  the user has nothing to look at.
- It travels as a **raw HTTP request block** (request line, headers, body, verbatim as sent), with
  session tokens redacted to `<SESSION>`. Not a `curl` command, not prose, not "I sent a POST to
  /api/orders with a modified id."
- It travels with `hostname` / `port` / `usesHttps` — `create_repeater_tab` requires all three.
- Nobody rewrites it along the way. A request that got "cleaned up" between the tester and the
  report is a request that may no longer reproduce.

If a tester hands back a finding with no raw request block, the orchestrator sends it back for one
rather than passing it to validation.

## Reporting — one Repeater tab per confirmed finding

For every **confirmed** finding, `reporter-agent` calls `create_repeater_tab` once with the exact
PoC request, and names the tab after the report file. Then:

- The report contains the raw request/response as text (evidence, portable, survives the project
  file being closed).
- Burp contains the same request, loaded and ready — the user hits **Send** to reproduce it by
  hand, tweak it, or capture a screenshot for the program's submission form.

`create_repeater_tab` **does not send the request** — the tab is staged, not fired. That's why it's
the right tool at reporting time: filing a report generates zero additional traffic against the
target, and the re-send is the human's deliberate action. One tab per finding, created once — do
not loop `send_http1_request` at report time to "re-verify"; validation already happened.
