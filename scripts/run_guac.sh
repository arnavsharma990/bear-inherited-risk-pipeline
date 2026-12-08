#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Start a disposable GUAC backend, ingest a CycloneDX SBOM, verify it, then stop.
#
# Requires guacgql and guacone (GUAC v1.1.0 or newer) on PATH, or set
# GUAC_GQL_BIN and GUACONE_BIN. This is an optional integration; the core
# analysis does not need GUAC.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SBOM="${1:-$ROOT/data/flask-sbom/guac/flask.cdx.json}"
OUT="${2:-$ROOT/data/flask-sbom/guac/verification.json}"
PORT="${GUAC_PORT:-18787}"
GUAC_GQL_BIN="${GUAC_GQL_BIN:-guacgql}"
GUACONE_BIN="${GUACONE_BIN:-guacone}"

if ! command -v "$GUAC_GQL_BIN" >/dev/null 2>&1; then
  echo "Missing $GUAC_GQL_BIN. Install GUAC or set GUAC_GQL_BIN." >&2
  exit 1
fi
if ! command -v "$GUACONE_BIN" >/dev/null 2>&1; then
  echo "Missing $GUACONE_BIN. Install GUAC or set GUACONE_BIN." >&2
  exit 1
fi
if [[ ! -f "$SBOM" ]]; then
  echo "SBOM not found: $SBOM" >&2
  exit 1
fi

LOG_DIR="$(mktemp -d)"
"$GUAC_GQL_BIN" --gql-backend keyvalue --gql-listen-port "$PORT" >"$LOG_DIR/server.log" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true; rm -rf "$LOG_DIR"' EXIT

for _ in $(seq 1 30); do
  if curl -s "http://127.0.0.1:$PORT/query" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

"$GUACONE_BIN" collect --gql-addr "http://127.0.0.1:$PORT/query" files "$SBOM" >"$LOG_DIR/ingest.log" 2>&1
python3 "$ROOT/scripts/guac_verify.py" \
  --sbom "$SBOM" \
  --endpoint "http://127.0.0.1:$PORT/query" \
  --out "$OUT"
