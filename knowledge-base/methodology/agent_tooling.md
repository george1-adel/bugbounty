---
name: agent_tooling
description: How this agent performs the workflows a human hunter runs inside Burp Suite — Repeater and Collaborator through Burp MCP, and Autorize, Intruder, Turbo Intruder, Sequencer and Param Miner as scripts, since those are GUI extensions with no MCP surface. Read this before any access-control / injection / race / brute-force task.
---

# Agent Tooling — Burp's Workflows, Half Through Burp and Half Scripted

Most published web-hunting methodology (including the source material several of this project's
knowledge files were built from) assumes a human sitting in front of **Burp Suite**, clicking
through Repeater, Autorize, Intruder, Turbo Intruder, Sequencer, Param Miner, and Collaborator.

Burp's **MCP Server** now closes part of that gap: Repeater, Collaborator, Proxy history, and
staging requests for the human are all reachable programmatically (see
`knowledge-base/methodology/burp_mcp.md`). What it does **not** reach is Burp's interactive
*extensions* — Autorize, Param Miner, Turbo Intruder, Sequencer have no MCP surface and remain
unreachable to an agent. So when a technique says "do X in Burp," check which half it falls in: if
it's sending, reading history, or OOB, drive Burp directly; if it's one of those extensions,
translate it to the agent-executable equivalent below — the *technique* is what matters, not the tool.

Three execution surfaces are available:

1. **Burp MCP tools** (`mcp__burp__*`) — **preferred for low-volume, precise work.** Burp's MCP
   Server extension exposes Burp's engine over MCP, so the GUI limitation above no longer applies to
   Repeater (`send_http1_request`), Proxy history (`get_proxy_http_history_regex`), Collaborator
   (`generate_collaborator_payload` / `get_collaborator_interactions`), and staging requests for the
   human (`create_repeater_tab`, `send_to_intruder`). Everything sent this way is visible to the user
   inside Burp, which is why it beats raw curl when volume is small. **Read
   `knowledge-base/methodology/burp_mcp.md` before using it.** Requires Burp running with the MCP tab
   enabled; if it isn't, say so and fall back to (2).
2. **Bash + Python/curl** — always available to every tester agent. `python3` in the sandbox has
   `requests`, `httpx`, `bs4`, etc. This is the portable default for anything scripted; when in
   doubt, script it. Point low-volume local scripts at `http://127.0.0.1:8080` (with `-k` /
   `verify=False`) so their traffic still lands in Burp's Proxy history.
3. **Caido MCP tools** (`mcp__caido__*`) — the equivalent surface for engagements wired up with
   Caido instead of Burp. A tester uses these only if its own `tools:` grants them. Caido also
   passively captures all `agent-browser` traffic. Every "Caido variant" note below applies equally
   to the Burp tool of the same shape.

Interactive Burp *extensions* (Autorize, Param Miner, Turbo Intruder, Sequencer) still have no MCP
surface — those workflows stay scripted, exactly as translated below.

Sessions for "attacker" and "victim" come from `state/session.md` (and, for multi-identity tests,
the multiple accounts captured there — e.g. Gmail `+attacker` / `+victim` addresses). Read them
from there; never hardcode cookies in a script that gets committed.

## Where things run — high-volume operations go to the VPS, never the local link

**Hard rule: any operation that sends many requests runs on the VPS, not locally.** The local
internet connection is metered/limited, so high-volume outbound traffic must leave the VPS's link
instead. This applies to **all** agents.

**Runs on the VPS (offload it):**
- **Fuzzing** — `ffuf`, `feroxbuster`, parameter mining at scale (`arjun`), content discovery.
- **Brute-force / mass DNS** — subdomain brute (`shuffledns`), mass resolve (`puredns`/`dnsx`), any
  wordlist-driven guessing.
- **Mass probing / scanning** — `httpx`/`nuclei` over large host lists, `masscan`/`nmap`.
- **OOB listeners** — `interactsh-client` / Collaborator-style servers (they need the VPS's public
  IP for callbacks anyway — this is both the metering fix and the correct home for them).
- **Anything that fires hundreds-plus requests** (e.g. race windows, large `caido_batch_send`).

**Can stay local (low volume):** a handful of `curl`/Repeater-style requests, reading a page,
diffing a few requests, editing files, analysis. Rule of thumb: **more than a few dozen requests,
or a wordlist involved → VPS.**

**How** (connection details in `state/vps.md`, gitignored — read it for the exact key/host). The
toolchain is installed in `~/go/bin` on the VPS, which is **not** on the default non-interactive SSH
PATH — so **always prepend it** (and prepend it *first*, so `httpx` resolves to ProjectDiscovery's,
not the Python `httpx` shadow in `~/.local/bin`):
```bash
KEY=$HOME/Downloads/bugbounty.pem; VPS=ubuntu@13.60.179.191
R='export PATH=$HOME/go/bin:$PATH'                                          # go/bin FIRST
ssh -i "$KEY" "$VPS" "$R; ffuf -w wl.txt -u https://target/FUZZ -o out.json"  # run heavy work there
scp -i "$KEY" "$VPS":~/out.json ./                                          # pull results back to analyze
```
Installed there: `subfinder httpx dnsx puredns shuffledns massdns ffuf nuclei katana gau gotator
amass assetfinder findomain gospider unfurl anew cero waybackurls hakrawler qsreplace gf` (+ gf
patterns in `~/.gf`), the XSS reflection pipeline `Gxss kxss dalfox`, the JS-mining stack `jsluice subjs trufflehog` (the
JS-Miner equivalent) plus **`sourcemapper`** (`-url`/`-jsurl`/`-dir` → reconstruct original TS/JS from a
`.map`, output to `-output <dir>`) and **`metis`** (Arm's LLM code-review CLI, in `~/tools/metis-venv`,
symlinked on PATH — run over the reconstructed source for secrets/sinks/auth logic; needs an LLM-provider
key configured before use), `byp4xx` (403/401 bypasser) + `~/tools-bypass403/bypass-403.sh`, `sqlmap` (+ `~/Atlas` tamper
suggester) for SQLi, the GraphQL kit `clairvoyance` + `~/graphw00f` + `~/graphql-cop` + `~/GraphQLmap`,
the content-discovery kit `ffuf feroxbuster kr` + **SecLists at `~/SecLists`**, `wpscan` (WordPress),
and `arjun uro` via pip. Run the tool
on the VPS, write its output to a file there, pull the file back, and reason over it locally. If the
VPS is unreachable, that's a **blocker** to report to the orchestrator (same as a CAPTCHA) — don't
silently fall back to hammering the local link.

## Autorize → `scripts/autorize.py` (you operate it — no human sets the rules)

**What Autorize does:** you browse as the victim; it silently replays each request with the
*attacker's* session and reports Bypassed / Enforced per request. Its catch is that a human first
has to hand-write its **enforcement-detector rules** — "this string means Enforced, that status
means Bypassed" — for each target.

**You don't need a human to do that.** You're the tester, and unlike the Burp extension you can
*calibrate the target yourself* and read each response. So the tool `scripts/autorize.py` does only
the mechanical part — replay every captured request under other identities and line each response
up against the baseline — and hands **you** the raw comparison material to judge. Rules are
optional and, when used, **you derive them at runtime from what you observed**; they are never
pre-baked into the tool or set by the user.

Run it as a five-step loop:

**1. Get the baseline request set.** These are the victim's real authenticated requests — recon
already captures a clean set during the human-eyes pass (see
`../reconnaissance/attack_surface_mapping.md`). Either reuse that, or pull history with
`caido_list_requests`. One JSON request per line (`method`, `url`, `headers`, `body`), optionally
with a captured `baseline` block; the tool re-fetches the baseline with the `victim` identity if
it's missing.

**2. Set up the identities yourself** from `state/session.md` — you write the config, no one hands
it to you. At least two, the way Autorize does three columns (victim / low-priv / unauth):
```json
{
  "victim":     {"headers": {"Cookie": "<victim session from state/session.md>"}},
  "identities": {
    "attacker": {"headers": {"Cookie": "<lower-priv session>"}},
    "unauth":   {"strip": ["Cookie", "Authorization"]}
  },
  "filters": {"exclude_ext": [".js",".css",".png",".svg",".woff"], "exclude_status": [301,302]}
}
```

**3. Calibrate the target's enforcement fingerprint — this is the step that replaces hand-written
rules.** Before trusting any verdict, send the attacker identity at one endpoint you *know* it must
not reach, and note exactly what a genuine denial looks like on *this* app: the status (401? 403?
a 200 with a JSON `"error"`? a redirect to `/login`?), and any denial marker string. Do the same
for one endpoint it's *allowed* — that's what success looks like. Now you know the two poles for
this target instead of guessing.

**4. Replay, and either reason over the evidence or auto-classify.**
```bash
python3 scripts/autorize.py --requests state/recon/victim_reqs.jsonl --config state/autorize.json
```
- **Small set (tens of requests):** run with *no* `rules` — every request comes back `REVIEW` with
  full evidence (per identity: status, `delta_len`, `same_body_as_baseline`, a body `snippet`).
  Read each and classify with your own judgment. This is where you beat Autorize — you're not
  blind to a 200-that-actually-says-"access denied-in-the-body".
- **Large set (hundreds):** turn the fingerprint from step 3 into `rules` and add them to the
  config so the tool auto-labels, and you only hand-read the ambiguous `REVIEW` ones:
  ```json
  "rules": [
    {"verdict": "ENFORCED", "any": [{"status_in": [401,403]}, {"body_contains": "<denial marker you saw in step 3>"}]},
    {"verdict": "BYPASSED", "all": [{"status_eq_baseline": true}, {"len_within": 48}]}
  ]
  ```
  Rules are evaluated in order, first match wins; the marker/threshold values are *yours*, taken
  from calibration, not defaults.

**5. Confirm before reporting.** `BYPASSED` from a status/length match is a **candidate, not
proof** (Autorize's own weakness carries over). Read the actual body: is the returned data
genuinely the victim's, and genuinely sensitive? A `REVIEW` you inspect beats a missed real bypass.

**Verdicts:** `BYPASSED` = the other identity got what the victim got (authz not enforced) →
candidate. `ENFORCED` = correctly denied. `REVIEW` = neither clean-cut (e.g. 200 but a different
length — partial data? filtered fields?) → you read the evidence and decide.

**Caido variant (same logic through MCP):** `caido_list_requests` to pull history →
`caido_batch_send` with the attacker's session → `caido_diff_responses` to compare. Use it when
the engagement has Caido wired up; the script is the always-available fallback. Either way *you*
run it and *you* judge — there's no human in this loop setting rules.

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

## Burp active scan "reflected input" (whole-target reflection hunt) → Gxss/kxss, then MANUAL

**What the researcher actually did:** he ran Burp's active scan with **every issue check turned OFF
except "input reflected/stored in the response" + "suspicious input transformation"** — i.e. he used
the scanner **only as a reflection finder** across all in-scope requests, then did **all** the XSS
work **by hand**. He did **not** run an automated XSS/payload scanner. Reproduce *that*: automate the
**reflection detection** only; keep the actual testing manual.

**Agent equivalent — reflection DETECTION as a CLI pipeline (VPS, low-and-slow), then manual:**

```bash
# 1) collect every param-bearing URL for the target (endpoints.md + archives + a crawl)
cat state/attack-surface/endpoints.md state/recon/*.txt 2>/dev/null | grep -Eo 'https?://[^ ]+' \
  | anew urls.txt
gau "$TARGET" --subs | anew urls.txt ; waybackurls "$TARGET" | anew urls.txt
katana -u "https://$TARGET" -jc -silent | anew urls.txt

# 2) normalize/dedupe (collapse near-duplicate param sets), keep XSS-candidate URLs
cat urls.txt | uro | gf xss | anew xss_candidates.txt

# 3) REFLECTION DETECTION = the Burp "input reflected" scan. Gxss marks which params reflect a
#    marker; kxss reports which special chars come back UNENCODED per param.
cat xss_candidates.txt | Gxss -c 20 | tee gxss_hits.txt
cat xss_candidates.txt | kxss | tee kxss_hits.txt      # e.g. "URL: ...  Unfiltered: [ \" < > ]"
```

- **`Gxss`/`kxss` = the reflection finder** — the automated version of the researcher's canary
  (`arson`) + auto-scroll. The kxss "unfiltered chars" list is your first read on whether the context
  is breakable. **This is the whole of the automation.**
- **Everything after is MANUAL** (that's the methodology, see `../vulnerabilities/xss/README.md`):
  canary each reflection, read its **context + Content-Type**, **characterize the WAF** (catch/bypass
  columns), **break out** per context, and assess **weaponization** against the compensating controls.
- **Hidden params** the URL set missed → `arjun` first (below), then push its finds through step 3.
- **Rate discipline:** these fire many requests → **VPS**, low-and-slow (`-c`/delay = the "resource
  pool" equivalent).

**Do NOT lean on a full auto XSS scanner.** `dalfox` is installed on the VPS, but it is **not** this
methodology — the researcher deliberately avoided auto XSS scanners because public unauth surface is
"already fuzzed to death" by them, and the real bugs need manual understanding of context +
compensating controls. Use `dalfox` at most as a quick optional triage; treat any hit as an
unverified lead to reproduce **by hand**, never as the finding.

**Caido variant (proxy-driven, when Caido is wired):** `caido_list_requests` → replay each with a
canary via `caido_batch_send` → `caido_diff_responses` to find where it reflects. Same
reflection-detection idea through MCP; the rest stays manual.

## Param Miner (hidden parameters) → arjun

`arjun -u <url> -m POST` finds parameters the endpoint silently honors — the same hidden-param
surface Param Miner finds. Directly relevant to the transcript's "add extra GraphQL arguments /
mass-assignment fields" technique.

## 403 Bypasser (Burp ext) → byp4xx

Hit a `403/401` on a host or path? The agent-executable replacement for Burp's "403 Bypasser" is
**`byp4xx`** (on the VPS) — it sweeps verb/method fuzzing, bypass/IP-spoof headers, and path mutations
in one run: `byp4xx https://target/admin/console`. Full technique list (headers, path tricks, API
version downgrades, param pollution, protocol, brute) in `403_401_bypass.md`. A real bypass is a
broken-access-control finding *and* unlocks surface for other specialists.

## Collaborator (OOB) → interactsh

`interactsh-client -v` gives a unique `*.oast.fun` domain and prints inbound DNS/HTTP hits — the
agent-executable OOB oracle for blind SSRF, blind injection, host-header/email link theft, etc.
(Already the standard in this project's SSRF doc.)

## The general rule

Any tool a technique names — reach for the agent-executable equivalent, not the GUI it was
described in. If a workflow genuinely can't be scripted or driven via Caido MCP and truly needs a
human at a GUI (rare), that's a **blocker** to report to the orchestrator (same handling as a
CAPTCHA), not something to fake or skip.
