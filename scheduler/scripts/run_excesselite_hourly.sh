#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

mkdir -p logs/excesselite output

STATE_INPUT="${1:-${EXCESSELITE_STATE:-}}"

slugify() {
  echo "$1" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/_/g; s/^_+|_+$//g'
}

if [[ -n "$STATE_INPUT" ]]; then
  STATE_SLUG="$(slugify "$STATE_INPUT")"
  OUTPUT_DIR="output/excesselite/${STATE_SLUG}"
  LOCK_FILE="logs/excesselite/excesselite_${STATE_SLUG}.lock"
  STORAGE_STATE="output/excesselite_storage_state_${STATE_SLUG}.json"
  mkdir -p "$OUTPUT_DIR"

  python sites/excesselite/run.py \
    --headless \
    --state "$STATE_INPUT" \
    --output-dir "$OUTPUT_DIR" \
    --lock-file "$LOCK_FILE" \
    --lock-timeout-seconds "${EXCESSELITE_LOCK_TIMEOUT_SECONDS:-7200}" \
    --storage-state "$STORAGE_STATE"
  exit 0
fi

python sites/excesselite/run.py \
  --headless \
  --lock-file "logs/excesselite/excesselite_hourly.lock" \
  --lock-timeout-seconds "${EXCESSELITE_LOCK_TIMEOUT_SECONDS:-7200}" \
  --storage-state "output/excesselite_storage_state.json"
