#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Re-analyze the committed pilot dataset offline and prove the outputs are stable.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cp -R "$ROOT/data/pilot" "$TMP/run"
rm -rf "$TMP/run/cache"

PYTHONPATH="$ROOT/src" python3 -m bearpipe analyze --data "$TMP/run" >/dev/null

status=0
for file in \
  summary.json \
  run_metadata.json \
  observations.jsonl \
  report.md \
  report.html \
  dashboard.html \
  manifest.json \
  tables/ecosystem_summary.csv \
  tables/roots.csv \
  tables/packages.csv \
  tables/shared_packages.csv \
  tables/check_prevalence.csv \
  tables/check_prevalence_by_ecosystem.csv \
  tables/depth_distribution.csv \
  tables/missing_data.csv \
  tables/threshold_sensitivity.csv \
  tables/risk_bands.csv \
  tables/concentration.csv
do
  if ! cmp -s "$ROOT/data/pilot/$file" "$TMP/run/$file"; then
    echo "not reproducible: $file" >&2
    status=1
  fi
done

if [[ "$status" -eq 0 ]]; then
  echo "reproducible: committed pilot outputs match a fresh offline analysis"
fi
exit "$status"
