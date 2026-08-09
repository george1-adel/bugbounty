#!/usr/bin/env python3
"""
autorize.py — agent-operated access-control replay engine (the Autorize equivalent).

THE AGENT RUNS THIS, not a human. Burp's Autorize needs a person to pre-write the
"enforcement detector" rules (this string means Enforced, that status means Bypassed).
An AI tester doesn't: it can calibrate the target itself and read each response. So this
tool does the mechanical part (replay every captured request under OTHER identities and
line the responses up against the baseline) and hands the agent the raw comparison
material to judge. Rules are OPTIONAL — supply them only to auto-classify a large batch;
without them every request comes back as REVIEW with the evidence attached for the agent
to reason over.

Nothing target-specific is hardcoded here. Identities and baselines come from files the
agent prepares from recon (state/session.md, the clean request set recon captured).

--------------------------------------------------------------------------------------
INPUTS
  --requests FILE     JSONL, one captured "victim"/baseline request per line:
                        {"method","url","headers"?,"body"?,
                         "baseline"?:{"status","len","body_sha","snippet"}}
                      If "baseline" is absent, it is (re)fetched using the "victim"
                      identity from the config.
  --config FILE       JSON describing identities / filters / (optional) rules:
                        {
                          "victim":     {"headers": {...}},          # to capture baseline
                          "identities": {
                             "attacker": {"headers": {"Cookie": "..."}},
                             "unauth":   {"strip": ["Cookie","Authorization"]}
                          },
                          "filters": {"include_hosts":[...], "exclude_ext":[...],
                                      "exclude_status":[...]},
                          "rules":   [ <rule>, ... ],                # OPTIONAL, agent-derived
                          "default_verdict": "REVIEW"
                        }
  --timeout N         per-request timeout seconds (default 15)

A <rule> is:  {"verdict": "ENFORCED|BYPASSED|REVIEW", "all"?:[<m>...], "any"?:[<m>...]}
A matcher <m> is one of:
  {"status_in":[401,403]} {"status_eq_baseline":true}
  {"body_contains":"Access Denied"} {"body_not_contains":"..."}
  {"len_within":48}            # |len - baseline_len| <= 48
  {"body_sha_eq_baseline":true}
Rules are evaluated in order; the first whose matchers all hold wins. No rule matches
=> default_verdict.

OUTPUT
  stdout: JSONL, one record per (request), with baseline + each identity's outcome and
          verdict. Machine-readable — the agent consumes this.
  stderr: a short human-readable table so a watching human can eyeball it.

VERDICTS (meaning, so the agent interprets consistently)
  BYPASSED  the other identity got what the victim got (same status, ~same body) ->
            authorization NOT enforced -> CANDIDATE, must be confirmed as real+sensitive.
  ENFORCED  the other identity was correctly denied (401/403 / a known denial marker).
  REVIEW    neither clean-cut (e.g. 200 but a different length: partial data? filtered
            fields?) -> the agent reads snippet/delta and decides. Prefer a REVIEW you
            inspect over a missed bypass.
"""
import argparse, hashlib, json, sys
from urllib.parse import urlsplit

try:
    import requests
except ImportError:
    sys.exit("autorize.py needs `requests` (pip install requests)")

STATIC_EXT = (".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".woff",
              ".woff2", ".ico", ".map", ".ttf")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def snippet(b: bytes, n: int = 200) -> str:
    return b[:n].decode("utf-8", "replace")


def build_headers(base: dict, ident: dict) -> dict:
    """Overlay an identity onto the request's own headers: set its headers, strip named ones."""
    h = {k: v for k, v in (base or {}).items()}
    for k in ident.get("strip", []):
        for existing in list(h):
            if existing.lower() == k.lower():
                del h[existing]
    h.update(ident.get("headers", {}))
    return h


def passes_filters(url: str, status: int, filt: dict) -> bool:
    host = urlsplit(url).netloc
    path = urlsplit(url).path.lower()
    if filt.get("include_hosts") and host not in filt["include_hosts"]:
        return False
    if any(path.endswith(e) for e in filt.get("exclude_ext", STATIC_EXT)):
        return False
    if status in filt.get("exclude_status", []):
        return False
    return True


def match(m: dict, baseline: dict, resp) -> bool:
    body = resp.content
    if "status_in" in m:            return resp.status_code in m["status_in"]
    if "status_eq_baseline" in m:   return (resp.status_code == baseline["status"]) == m["status_eq_baseline"]
    if "body_contains" in m:        return m["body_contains"].encode() in body
    if "body_not_contains" in m:    return m["body_not_contains"].encode() not in body
    if "len_within" in m:           return abs(len(body) - baseline["len"]) <= m["len_within"]
    if "body_sha_eq_baseline" in m: return (sha(body) == baseline.get("body_sha")) == m["body_sha_eq_baseline"]
    return False


def classify(baseline: dict, resp, rules, default: str) -> str:
    for rule in rules:
        alls = rule.get("all", [])
        anys = rule.get("any", [])
        if all(match(m, baseline, resp) for m in alls) and (not anys or any(match(m, baseline, resp) for m in anys)):
            return rule["verdict"]
    return default


def fetch(sess, req, headers, timeout):
    return sess.request(req["method"], req["url"], headers=headers,
                        data=req.get("body"), allow_redirects=False, timeout=timeout)


def main():
    ap = argparse.ArgumentParser(description="Agent-operated Autorize-equivalent replay engine")
    ap.add_argument("--requests", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--timeout", type=float, default=15)
    args = ap.parse_args()

    cfg = json.load(open(args.config))
    identities = cfg.get("identities", {})
    filt = cfg.get("filters", {})
    rules = cfg.get("rules", [])
    default_verdict = cfg.get("default_verdict", "REVIEW")
    victim = cfg.get("victim", {})

    if not identities:
        sys.exit("config has no `identities` to replay as — nothing to do")

    sess = requests.Session()
    print(f"{'REQUEST':<48} " + " ".join(f"{n:>10}" for n in identities), file=sys.stderr)

    for line in open(args.requests):
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        base = req.get("baseline")

        # Capture the baseline with the victim identity if the request didn't carry one.
        if base is None:
            vh = build_headers(req.get("headers", {}), victim)
            try:
                vr = fetch(sess, req, vh, args.timeout)
            except Exception as e:
                print(json.dumps({"url": req["url"], "error": f"baseline fetch failed: {e}"}))
                continue
            base = {"status": vr.status_code, "len": len(vr.content),
                    "body_sha": sha(vr.content), "snippet": snippet(vr.content)}

        if not passes_filters(req["url"], base["status"], filt):
            continue

        record = {"method": req["method"], "url": req["url"], "baseline": base, "identities": {}}
        row = []
        for name, ident in identities.items():
            headers = build_headers(req.get("headers", {}), ident)
            try:
                r = fetch(sess, req, headers, args.timeout)
            except Exception as e:
                record["identities"][name] = {"error": str(e)}
                row.append("ERR")
                continue
            verdict = classify(base, r, rules, default_verdict)
            record["identities"][name] = {
                "status": r.status_code,
                "len": len(r.content),
                "delta_len": len(r.content) - base["len"],
                "body_sha": sha(r.content),
                "same_body_as_baseline": sha(r.content) == base.get("body_sha"),
                "snippet": snippet(r.content),
                "verdict": verdict,
            }
            row.append(verdict)
        print(json.dumps(record))
        marker = f"{req['method']} {req['url']}"
        print(f"{marker[:48]:<48} " + " ".join(f"{v:>10}" for v in row), file=sys.stderr)


if __name__ == "__main__":
    main()
