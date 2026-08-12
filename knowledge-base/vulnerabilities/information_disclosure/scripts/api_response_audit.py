#!/usr/bin/env python3
"""
api_response_audit.py — audit API responses for excessive data exposure (OWASP API3:2023).

Three checks in one pass, per endpoint:
  1. Recursive field enumeration — every field name including nested objects and array elements.
     Top-level `jq 'keys'` is how real over-exposure gets missed.
  2. Sensitive-value scan — provider secret formats and PII regexes over the raw response text.
  3. Sensitive-field-name scan — quoted keys matching ../wordlists/sensitive_response_fields.txt.

Optionally diffs the returned fields against the fields the UI actually renders, so the remainder
is the over-exposure.

Usage:
    python3 api_response_audit.py --base https://target.com/api/v1 \\
        --token "$TOKEN" \\
        --endpoint "GET /users/me" --endpoint "GET /orders" \\
        [--ui-fields ui_fields.json] [--json out.json]

`ui_fields.json` maps a path to the field set the frontend displays, e.g.:
    {"/users/me": ["name", "email", "avatar_url", "role"]}

Run the pair of accounts separately (attacker token, victim token) and diff the outputs to
separate over-exposure from cross-account access — the latter is IDOR and belongs to idor-agent.
"""
import argparse
import json
import os
import re
import sys

try:
    import requests
except ImportError:
    sys.exit("requires: pip install requests")

HERE = os.path.dirname(os.path.abspath(__file__))
FIELD_LIST = os.path.join(HERE, "..", "wordlists", "sensitive_response_fields.txt")

# Patterns mirror ../payloads/secret_regex_patterns.md
SENSITIVE_PATTERNS = {
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "phone": r"(\+?1?\s?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b",
    "bcrypt_hash": r"\$2[aby]?\$\d{2}\$[./A-Za-z0-9]{53}",
    "api_key": r"(?:api[_-]?key|apikey)[\"\s:=]+[\"']?([a-zA-Z0-9_\-]{20,})",
    "internal_ip": r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b",
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "google_key": r"AIza[0-9A-Za-z\-_]{35}",
    "stripe_secret": r"sk_live_[0-9a-zA-Z]{24,}",
    "github_token": r"ghp_[a-zA-Z0-9]{36}",
    "jwt": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    "uuid": r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
}

DEBUG_KEYWORDS = (
    "stack trace", "traceback", "at com.", "at org.", 'file "', "exception", "sql", "query",
)

DEBUG_HEADERS = (
    "X-Debug-Token", "X-Debug-Info", "Server", "X-Powered-By", "X-Request-Id",
    "X-Correlation-Id", "X-Backend-Server", "X-Runtime", "X-Version", "X-Build-Version",
)


def load_sensitive_fields(path=FIELD_LIST):
    try:
        with open(path) as fh:
            return [
                ln.strip() for ln in fh
                if ln.strip() and not ln.lstrip().startswith("#")
            ]
    except OSError:
        return ["password", "password_hash", "token", "ssn", "secret", "api_key"]


def extract_fields(obj, prefix=""):
    """Recursively collect every field path in a JSON document."""
    fields = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else k
            fields.append(full)
            fields.extend(extract_fields(v, full))
    elif isinstance(obj, list) and obj:
        fields.extend(extract_fields(obj[0], f"{prefix}[]"))
    return fields


def top_level_fields(data):
    """Best-effort set of the item-level keys, handling lists and paginated wrappers."""
    if isinstance(data, list):
        return set(data[0].keys()) if data and isinstance(data[0], dict) else set()
    if isinstance(data, dict):
        items_key = next(
            (k for k, v in data.items() if isinstance(v, list) and v and isinstance(v[0], dict)),
            None,
        )
        if items_key:
            return set(data[items_key][0].keys())
        return set(data.keys())
    return set()


def scan_text(endpoint, text, sensitive_fields):
    findings = []
    for name, pattern in SENSITIVE_PATTERNS.items():
        matches = re.findall(pattern, text)
        if matches:
            sample = matches[0] if isinstance(matches[0], str) else str(matches[0])
            findings.append({
                "endpoint": endpoint,
                "type": "sensitive_value",
                "pattern": name,
                "count": len(matches),
                "sample": (sample[:20] + "...") if len(sample) > 20 else sample,
            })
    lowered = text.lower()
    for field in sensitive_fields:
        if f'"{field}"' in lowered or f"'{field}'" in lowered:
            findings.append({
                "endpoint": endpoint,
                "type": "sensitive_field",
                "field_name": field,
            })
    return findings


def parse_endpoint(spec):
    parts = spec.split(None, 1)
    return (parts[0].upper(), parts[1]) if len(parts) == 2 else ("GET", parts[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="API base URL, e.g. https://target.com/api/v1")
    ap.add_argument("--token", default=None, help="Bearer token (omit to test unauthenticated)")
    ap.add_argument("--endpoint", action="append", required=True,
                    help='"GET /users/me" — repeatable')
    ap.add_argument("--ui-fields", default=None, help="JSON map of path -> fields the UI renders")
    ap.add_argument("--json", default=None, help="write full results to this file")
    args = ap.parse_args()

    sensitive_fields = load_sensitive_fields()
    headers = {"Content-Type": "application/json"}
    if args.token:
        headers["Authorization"] = f"Bearer {args.token}"

    ui_fields = {}
    if args.ui_fields:
        with open(args.ui_fields) as fh:
            ui_fields = {k: set(v) for k, v in json.load(fh).items()}

    results = []
    for spec in args.endpoint:
        method, path = parse_endpoint(spec)
        url = f"{args.base.rstrip('/')}{path}"
        try:
            resp = requests.request(method, url, headers=headers, timeout=30)
        except requests.RequestException as exc:
            print(f"[ERROR] {method} {path}: {exc}")
            continue

        entry = {"endpoint": f"{method} {path}", "status": resp.status_code}
        print(f"\n=== {method} {path} -> {resp.status_code} ===")

        # Debug/version headers
        leaked_headers = {
            h: resp.headers[h] for h in DEBUG_HEADERS if h in resp.headers
        }
        if leaked_headers:
            entry["debug_headers"] = leaked_headers
            for h, v in leaked_headers.items():
                print(f"  [HEADER] {h}: {v}")

        # Error-body leakage
        if resp.status_code >= 400:
            low = resp.text.lower()
            if any(kw in low for kw in DEBUG_KEYWORDS):
                entry["error_leak"] = True
                print("  [DEBUG LEAK] error body contains a stack trace or query text")

        try:
            data = resp.json()
        except ValueError:
            entry["findings"] = scan_text(f"{method} {path}", resp.text, sensitive_fields)
            results.append(entry)
            continue

        all_fields = extract_fields(data)
        entry["field_count"] = len(all_fields)
        entry["fields"] = sorted(set(all_fields))
        print(f"  {len(set(all_fields))} distinct field paths returned")

        findings = scan_text(f"{method} {path}", resp.text, sensitive_fields)
        entry["findings"] = findings
        for f in findings:
            label = f.get("pattern") or f.get("field_name")
            print(f"  [FINDING] {f['type']}: {label}")

        expected = ui_fields.get(path)
        if expected is not None:
            excess = top_level_fields(data) - expected
            entry["excess_fields"] = sorted(excess)
            if excess:
                print(f"  EXCESS FIELDS (not shown in UI): {len(excess)}")
                for field in sorted(excess):
                    print(f"    - {field}")

        results.append(entry)

    if args.json:
        with open(args.json, "w") as fh:
            json.dump(results, fh, indent=2)
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
