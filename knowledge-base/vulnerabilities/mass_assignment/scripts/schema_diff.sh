#!/usr/bin/env bash
# Mass-assignment recon helpers. Source: HackTricks. Read the full model schema, and mine JS for
# privileged field names. Heavy param mining (arjun) runs on the VPS.
set -u
URL="${1:?usage: schema_diff.sh <object-url> [bundle.js]}"
TOKEN="${TOKEN:-}"
AUTH=(); [ -n "$TOKEN" ] && AUTH=(-H "Authorization: Bearer $TOKEN")

echo "== full property list of the object (the leaked model schema) =="
curl -s "$URL" "${AUTH[@]}" | jq -r 'paths(scalars) | map(tostring) | join(".")' | sort -u

if [ -n "${2:-}" ]; then
  echo "== privileged field names referenced in the JS bundle =="
  strings "$2" | grep -iE 'role|admin|isAdmin|permission|status|tenant|owner|discount|credit|verified|webhook' | sort -u | head -40
fi

# Param mining (Param-Miner equivalent) — run on the VPS:
#   arjun -u "$URL" -m PUT,PATCH,POST -w knowledge-base/vulnerabilities/mass_assignment/payloads/privileged_fields.txt
