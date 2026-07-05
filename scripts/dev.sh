#!/usr/bin/env bash
# Start the full local stack: mymind-api + Reflex frontend.
# This script ensures the API is running, then starts the Reflex dev server.
set -euo pipefail
cd "$(dirname "$0")/.."

log() { printf '\033[36m[dev]\033[0m %s\n' "$*"; }
die() { printf '\033[31m[dev] %s\033[0m\n' "$*" >&2; exit 1; }

API_BASE="${API_BASE:-http://localhost:3001}"
REFLEX_PORT="${REFLEX_PORT:-3000}"
API_PORT="${API_BASE##*:}"

# Check if API is already running
log "checking if mymind-api is running at ${API_BASE}/health"
if curl -fsS -m 2 "${API_BASE}/health" >/dev/null 2>&1; then
  log "mymind-api already running ✔"
else
  log "mymind-api not running — starting it from ../mymind-api"

  API_DIR="../mymind-api"
  if [[ ! -d "$API_DIR" ]]; then
    die "mymind-api repo not found at $API_DIR — please start it manually."
  fi

  # Start the API in the background, with output to a log file
  API_LOG="/tmp/mymind-api_dev.log"
  log "starting mymind-api (logs → $API_LOG)"
  (
    cd "$API_DIR"
    bun run dev >"$API_LOG" 2>&1
  ) &
  API_PID=$!

  # Wait for the API to come up (up to 30s)
  log "waiting for API to come up (up to 30s)..."
  for i in $(seq 1 30); do
    if curl -fsS -m 2 "${API_BASE}/health" >/dev/null 2>&1; then
      log "mymind-api is up ✔"
      break
    fi
    if ! kill -0 "$API_PID" 2>/dev/null; then
      log "mymind-api process died"
      cat "$API_LOG" >&2
      die "failed to start mymind-api — see log above"
    fi
    sleep 1
  done

  if ! curl -fsS -m 2 "${API_BASE}/health" >/dev/null 2>&1; then
    die "mymind-api never became reachable (logs → $API_LOG)"
  fi
fi

# Start Reflex frontend
log "starting Reflex frontend at http://localhost:${REFLEX_PORT}"
export API_BASE
uv run reflex run
