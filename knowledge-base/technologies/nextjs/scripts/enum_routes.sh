#!/usr/bin/env bash
# enum_routes.sh — Next.js route enumeration via the static-export build manifest.
# Source: HackTricks Next.js ("static export route discovery via _buildManifest").
# When nextExport/autoExport is on, Next.js exposes buildId in the HTML and serves a build manifest
# at /_next/static/<buildId>/_buildManifest.js whose sortedPages/route map enumerate every
# prerendered page with no brute force.
#
# Usage: ./enum_routes.sh http://target
set -euo pipefail
BASE="${1:?usage: enum_routes.sh <base-url>}"

build="$(curl -s "$BASE/" | grep -oE '"buildId":"[^"]+"' | head -1 | cut -d: -f2 | tr -d '"')"
if [ -z "${build:-}" ]; then
  echo "no buildId found in root HTML (not a static export, buildId stripped, or not Next.js)" >&2
  exit 1
fi
echo "buildId: $build" >&2

curl -s "$BASE/_next/static/${build}/_buildManifest.js" \
  | grep -oE '"(/[a-zA-Z0-9_\[\]\-/]+)"' | tr -d '"' | sort -u
