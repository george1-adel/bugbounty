#!/usr/bin/env bash
# WordPress black-box enumeration. Source: HackTricks. Authorized targets; heavy steps -> VPS.
set -u
T="${1:?usage: enum.sh https://target}"

echo "== core version =="
curl -s "$T/" | grep -oiE 'content="WordPress [0-9.]+"'; curl -s "$T/readme.html" | grep -oiE 'Version [0-9.]+' | head -1

echo "== plugins (from homepage) =="
curl -s "$T/" | grep -oE 'wp-content/plugins/[^/]+' | sort -u
echo "== themes =="
curl -s "$T/" | grep -oE 'wp-content/themes/[^/]+' | sort -u

echo "== users via wp-json =="
curl -s "$T/wp-json/wp/v2/users" | grep -oE '"slug":"[^"]+"' | sort -u
echo "== users via ?author brute (valid = 30x redirect to /author/<login>) =="
for i in $(seq 1 10); do
  loc=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "$T/?author=$i")
  echo "author=$i -> $loc"
done

echo "== xmlrpc enabled? =="
curl -s "$T/xmlrpc.php" -d '<methodCall><methodName>system.listMethods</methodName></methodCall>' | grep -oE '<string>[a-z.]+</string>' | head -20

# Full scan on the VPS:  wpscan --url "$T" --rua -e ap,at,tt,u [--api-token <T>]
