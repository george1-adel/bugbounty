#!/usr/bin/env bash
# probe_exposed_files.sh — status-code sweep over the sensitive-file / debug-endpoint wordlists.
#
# Usage: ./probe_exposed_files.sh https://target.com [wordlist]
#        default wordlist: ../wordlists/sensitive_files.txt
#
# A 200 is a LEAD, not a finding. An SPA catch-all returns 200 (with index.html) for every
# unmatched path — this script prints a content-length and a body preview so you can tell them
# apart. Confirm the BODY before reporting.
#
# Heavy when run over a full host list — run it on the VPS, not the local link.
set -uo pipefail

BASE="${1:?usage: $0 <base-url> [wordlist]}"
BASE="${BASE%/}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIST="${2:-$HERE/../wordlists/sensitive_files.txt}"

printf '%-6s %-10s %s\n' "CODE" "SIZE" "PATH"
printf '%-6s %-10s %s\n' "----" "----" "----"

grep -vE '^\s*(#|$)' "$LIST" | while read -r p; do
  path="${p#/}"
  read -r code size < <(
    curl --max-time 30 --connect-timeout 10 -sk \
      -o /tmp/.idisc_body -w '%{http_code} %{size_download}\n' "$BASE/$path"
  )
  [ "$code" = "404" ] && continue
  [ "$code" = "000" ] && continue
  printf '%-6s %-10s %s\n' "$code" "$size" "/$path"
  if [ "$code" = "200" ]; then
    echo "        preview: $(head -c 120 /tmp/.idisc_body | tr -d '\r\n' | tr -s ' ')"
  fi
done

rm -f /tmp/.idisc_body

cat <<'EOF'

Next steps for a real hit:
  .git/HEAD serving "ref: refs/heads/..."  -> git-dumper https://target/.git /tmp/target-repo
                                           -> trufflehog filesystem /tmp/target-repo
                                           -> gitleaks detect --source /tmp/target-repo -v
  .env / config.*                          -> finding only if it holds credentials, API keys,
                                              or connection strings (not generic settings)
  *.lock / package-lock.json               -> version inventory, hand to dependency-cve-agent
EOF
