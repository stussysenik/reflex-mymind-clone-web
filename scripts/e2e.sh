#!/usr/bin/env bash
# Golden-journey E2E gate — the required check before a production deploy.
#
# Drives a real browser (Playwright) through the product's golden journey against
# the LIVE local stack: SurrealDB + mymind-api (sibling repo) + this Reflex app.
#
# This script only *uses* the stack — it verifies the API is up, ensures the
# browser is installed, starts the Reflex app if it isn't already serving, runs the
# suite, and tears down only what it started. Bring up SurrealDB + mymind-api first
# (see ../mymind-api). Configure via env: API_BASE, E2E_BASE_URL, E2E_EMAIL,
# E2E_PASSWORD.
set -euo pipefail
cd "$(dirname "$0")/.."

API_BASE="${API_BASE:-http://localhost:3001}"
E2E_BASE_URL="${E2E_BASE_URL:-http://localhost:3000}"
export API_BASE E2E_BASE_URL

log() { printf '\033[36m[e2e]\033[0m %s\n' "$*"; }
die() { printf '\033[31m[e2e] %s\033[0m\n' "$*" >&2; exit 1; }

# 1. The API must be up (SurrealDB sits behind it, no public port). -----------
log "checking API health at ${API_BASE}/health"
curl -fsS -m 5 "${API_BASE}/health" >/dev/null \
  || die "API not reachable at ${API_BASE}/health — start SurrealDB + mymind-api first."

# 2. Ensure the Playwright browser is present (kept out of \`uv sync\`). --------
log "ensuring Playwright Chromium is installed"
uv run playwright install chromium

# 3. Start the Reflex app only if it isn't already serving. -------------------
STARTED_APP=""
APP_PID=""
cleanup() {
  if [[ -n "${APP_PID}" ]]; then
    log "stopping the Reflex app we started (pid ${APP_PID})"
    kill "${APP_PID}" 2>/dev/null || true
    wait "${APP_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT

if curl -fsS -m 3 "${E2E_BASE_URL}" >/dev/null 2>&1; then
  log "reusing the app already serving at ${E2E_BASE_URL}"
else
  log "starting \`reflex run\` (logs -> /tmp/reflex_e2e.log)"
  uv run reflex run >/tmp/reflex_e2e.log 2>&1 &
  APP_PID=$!
  STARTED_APP=1
  log "waiting for ${E2E_BASE_URL} to come up (up to ~90s)"
  for _ in $(seq 1 90); do
    if curl -fsS -m 2 "${E2E_BASE_URL}" >/dev/null 2>&1; then break; fi
    if ! kill -0 "${APP_PID}" 2>/dev/null; then
      cat /tmp/reflex_e2e.log >&2; die "reflex run exited early — see log above.";
    fi
    sleep 1
  done
  curl -fsS -m 2 "${E2E_BASE_URL}" >/dev/null 2>&1 \
    || { cat /tmp/reflex_e2e.log >&2; die "app never became reachable at ${E2E_BASE_URL}."; }
fi

# 4. Run the golden journey. --------------------------------------------------
log "running the golden-journey suite"
uv run pytest tests/e2e "$@"
log "golden journey passed ✔  ${STARTED_APP:+(app started by this script)}"
