#!/usr/bin/env bash
# scan_js_secrets.sh — crawl the JS referenced by a page and grep it for secrets.
#
# Usage: ./scan_js_secrets.sh https://target.com
#
# Patterns come from ../payloads/secret_regex_patterns.md.
# Publishable/browser keys are designed to ship client-side — verify a hit is a SECRET variant,
# is live, and belongs to the target before reporting it.
set -uo pipefail

BASE="${1:?usage: $0 <base-url>}"
BASE="${BASE%/}"
CURL=(curl --max-time 30 --connect-timeout 10 -sk)

KEYWORDS='(api[_-]?key|apikey|api[_-]?secret|aws[_-]?access|aws[_-]?secret|private[_-]?key|password|secret|token|auth|credential)'
PROVIDER='(AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|sk_live_[0-9a-zA-Z]{24,}|sk-[a-zA-Z0-9]{48}|ghp_[a-zA-Z0-9]{36}|xox[bpsa]-[0-9a-zA-Z-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)'

echo "=== HTML source: $BASE ==="
"${CURL[@]}" "$BASE/" | grep -inE "$KEYWORDS" | head -20

echo
echo "=== JS files referenced by the page ==="
"${CURL[@]}" "$BASE/" \
  | grep -oE 'src="[^"]*\.js[^"]*"' \
  | sed -E 's/^src="//; s/"$//' \
  | sort -u \
  | while read -r js; do
      case "$js" in
        http*)  url="$js" ;;
        //*)    url="https:$js" ;;
        /*)     url="$BASE$js" ;;
        *)      url="$BASE/$js" ;;
      esac
      body="$("${CURL[@]}" "$url")"
      hits="$(printf '%s' "$body" | grep -inE "$PROVIDER" | head -10)"
      kw="$(printf '%s' "$body" | grep -inE "$KEYWORDS" | head -10)"
      if [ -n "$hits" ] || [ -n "$kw" ]; then
        echo "--- $url"
        [ -n "$hits" ] && { echo "  [PROVIDER FORMAT]"; printf '%s\n' "$hits" | sed 's/^/    /'; }
        [ -n "$kw" ]   && { echo "  [KEYWORD]";        printf '%s\n' "$kw"   | sed 's/^/    /'; }
      fi
      # Flag a deployed source map for extract_sourcemap.js
      if "${CURL[@]}" -o /dev/null -w '%{http_code}' "$url.map" | grep -q '^200$'; then
        echo "  [SOURCE MAP] $url.map"
      fi
    done

echo
echo "=== Source-map references in the page ==="
"${CURL[@]}" "$BASE/" | grep -Eo '[^"[:space:]]+\.js\.map' | sort -u
