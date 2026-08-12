# Secret & PII Detection Patterns

Used against JS bundles, HTML source, extracted source-map output, config files, and raw API
response bodies. Two passes: **provider secret formats** (high confidence, few false positives)
and **PII value patterns** (noisier, needs context).

## Provider secret formats

| Type | Regex | Example shape |
|---|---|---|
| AWS Access Key | `AKIA[0-9A-Z]{16}` | `AKIAIOSFODNN7EXAMPLE` (this literal is a doc placeholder — not a finding) |
| Google API Key | `AIza[0-9A-Za-z\-_]{35}` | `AIzaSy…` |
| Stripe Secret Key | `sk_live_[0-9a-zA-Z]{24,}` | `sk_live_…` |
| OpenAI-style key | `sk-[a-zA-Z0-9]{48}` | `sk-…` |
| GitHub Token | `ghp_[a-zA-Z0-9]{36}` | `ghp_…` |
| Slack Token | `xox[bpsa]-[0-9a-zA-Z-]{10,}` | `xoxb-…` |
| Private Key (PEM) | `-----BEGIN PRIVATE KEY-----` | PEM block |
| JWT | `eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+` | header.payload.signature |
| Generic API key assignment | `(?:api[_-]?key\|apikey)["\s:=]+["']?([a-zA-Z0-9_\-]{20,})` | `api_key: "…"` |

**Keyword sweep** (lower confidence, run alongside the above to catch non-standard formats):

```
api[_-]?key|apikey|api[_-]?secret|aws[_-]?access|aws[_-]?secret|private[_-]?key|password|secret|token|auth|credential
```

Combined one-liner for a single JS file:

```bash
curl --max-time 30 --connect-timeout 10 -sk "https://target.com/static/app.js" | grep -nE \
  "(AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|sk-[a-zA-Z0-9]{48}|ghp_[a-zA-Z0-9]{36}|xox[bpsa]-[0-9a-zA-Z-]{10,})"
```

## PII / internal value patterns

| Type | Regex |
|---|---|
| Email | `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}` |
| Phone (NANP) | `(\+?1?\s?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})` |
| SSN | `\b\d{3}-\d{2}-\d{4}\b` |
| Credit card (Visa/MC/Amex) | `\b(?:4[0-9]{12}(?:[0-9]{3})?\|5[1-5][0-9]{14}\|3[47][0-9]{13})\b` |
| Credit card (loose) | `\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}` |
| bcrypt hash | `\$2[aby]?\$\d{2}\$[./A-Za-z0-9]{53}` |
| Internal IP (RFC1918) | `\b(?:10\.\d{1,3}\|172\.(?:1[6-9]\|2\d\|3[01])\|192\.168)\.\d{1,3}\.\d{1,3}\b` |
| IP address (any) | `\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}` |
| UUID | `[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}` |

## Build-time environment variables (source maps)

After extracting a source map, sweep the recovered tree for framework-public env vars — they are
assumed safe because they're "public", but routinely carry live service keys:

```bash
grep -r "NEXT_PUBLIC_" extracted_files/ | cut -d= -f1 | sort -u
```

## Before reporting a match

- Confirm it is a **secret** variant, not a designed-to-be-public publishable/browser key.
- Confirm it is **live** and **belongs to the target** — read-only identity call only, never a
  write, never anything that moves money or data.
- Discard documentation placeholders, `sk_test_…` keys, and rotated/dead keys.
