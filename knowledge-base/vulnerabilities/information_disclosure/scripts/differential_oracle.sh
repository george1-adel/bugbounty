#!/usr/bin/env bash
# differential_oracle.sh — probe an id range for existence/state oracles.
#
# Usage: ./differential_oracle.sh "https://target.com/api/users/{ID}" 1 50 [samples] ["Auth: Bearer x"]
#        {ID} is substituted with each id in the range.
#
# Four signals, in the order you should trust them:
#   status  — different code for existing vs non-existing
#   size    — different response length
#   time    — timing delta when status and size are normalised
#   etag    — presence/absence of a validator as an existence tell
#
# Differential oracles are STATISTICAL. `samples` (default 3) repeats each id so you can see
# variance; a delta that does not hold across repeats is noise, not a finding.
#
# Loops over an id range = heavy. Run it on the VPS, and respect the engagement's rate limits —
# add a delay if the program's RoE requires one.
set -uo pipefail

TEMPLATE="${1:?usage: $0 <url-with-{ID}> <start> <end> [samples] [extra-header]}"
START="${2:?start id}"
END="${3:?end id}"
SAMPLES="${4:-3}"
HEADER="${5:-}"

CURL=(curl --max-time 30 --connect-timeout 10 -sk -o /dev/null)
[ -n "$HEADER" ] && CURL+=(-H "$HEADER")

printf '%-8s %-8s %-10s %-10s %s\n' "ID" "CODE" "SIZE" "TIME" "ETAG"
printf '%-8s %-8s %-10s %-10s %s\n' "--" "----" "----" "----" "----"

for id in $(seq "$START" "$END"); do
  url="${TEMPLATE//\{ID\}/$id}"
  for _ in $(seq 1 "$SAMPLES"); do
    read -r code size time < <("${CURL[@]}" -w '%{http_code} %{size_download} %{time_total}\n' "$url")
    etag=$(curl --max-time 30 --connect-timeout 10 -skI ${HEADER:+-H "$HEADER"} "$url" \
             | grep -i '^etag:' | tr -d '\r' | cut -d' ' -f2-)
    printf '%-8s %-8s %-10s %-10s %s\n' "$id" "$code" "$size" "$time" "${etag:--}"
  done
done

cat <<'EOF'

Reading the output:
  - Sort by SIZE and look for two clusters; the larger cluster is usually "exists".
  - If CODE and SIZE are constant, sort by TIME — a consistent delta is a blind oracle.
  - An oracle is only reportable if the split holds across every sample for each id.
  - Confirmed enumeration is an input to idor-agent, not usually a standalone finding.
EOF
