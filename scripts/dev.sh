#!/usr/bin/env bash
# One command to host the whole local stack — self-hosted, on YOUR real corpus.
#
#   SurrealDB   127.0.0.1:8200  (persistent rocksdb — survives restarts)
#   mymind-api  127.0.0.1:3001
#   Reflex      127.0.0.1:3005  (frontend) / :8011 (backend)
#
# Ports are deliberately off :3000/:8000, which a sibling reflex-perplexica dev
# stack squats. On its FIRST boot this imports the latest corpus export from
# ../mymind-api/backups/*.surql (the itsmxzou@gmail.com data — see the
# `which-data-is-mine` note) and sets a local dev password; later boots reuse the
# data already on disk. One Ctrl-C tears the whole stack down.
#
# Usage:
#   scripts/dev.sh            full local stack (default)
#   scripts/dev.sh --remote   frontend only, pointed at the live hosted API
#
set -euo pipefail
cd "$(dirname "$0")/.."

# --- config (all overridable via env) ------------------------------------
API_DIR="${API_DIR:-../mymind-api}"
SURREAL_DATA="${SURREAL_DATA:-$API_DIR/.surreal-data}"
SURREAL_PORT="${SURREAL_PORT:-8200}"
SURREAL_NS="${SURREAL_NS:-mymind}"
SURREAL_DB="${SURREAL_DB:-mymind}"
SURREAL_USER="${SURREAL_USER:-root}"
SURREAL_PASS="${SURREAL_PASS:-root}"
SURREAL_URL="ws://127.0.0.1:${SURREAL_PORT}/rpc"
API_PORT="${API_PORT:-3001}"
API_BASE="http://localhost:${API_PORT}"
REFLEX_FRONTEND_PORT="${REFLEX_FRONTEND_PORT:-3005}"
REFLEX_BACKEND_PORT="${REFLEX_BACKEND_PORT:-8011}"
REMOTE_API="${REMOTE_API:-https://curate-your-own-network.stussysenik.com}"
DEV_EMAIL="itsmxzou@gmail.com"
DEV_USER_ID="user:ompesh45fnskawn3w6xc"
DEV_PASSWORD="${DEV_PASSWORD:-devpass123}"

log() { printf '\033[36m[dev]\033[0m %s\n' "$*"; }
die() { printf '\033[31m[dev] %s\033[0m\n' "$*" >&2; exit 1; }
surreal_health() { curl -fsS -m 2 "http://127.0.0.1:${SURREAL_PORT}/health" >/dev/null 2>&1; }
api_health() { curl -fsS -m 2 "${API_BASE}/health" >/dev/null 2>&1; }
sql() {
  surreal sql --endpoint "http://127.0.0.1:${SURREAL_PORT}" --user "$SURREAL_USER" \
    --pass "$SURREAL_PASS" --ns "$SURREAL_NS" --db "$SURREAL_DB" --json --hide-welcome
}
card_count() { # $1 = optional `WHERE …`; echoes an integer (0 on any failure)
  local where="${1:-}"
  echo "SELECT count() FROM card ${where} GROUP ALL;" | sql 2>/dev/null \
    | python3 -c 'import sys,json
d=json.load(sys.stdin)
print(d[0][0]["count"] if d and d[0] else 0)' 2>/dev/null || echo 0
}

# --- remote mode: frontend only ------------------------------------------
if [[ "${1:-}" == "--remote" ]]; then
  export API_BASE="$REMOTE_API"
  log "REMOTE mode — frontend only, API_BASE=$API_BASE"
  curl -fsS -m 8 "${API_BASE}/health" >/dev/null || die "remote API unreachable at ${API_BASE}/health"
  exec uv run reflex run --frontend-port "$REFLEX_FRONTEND_PORT" --backend-port "$REFLEX_BACKEND_PORT"
fi

[[ -d "$API_DIR" ]] || die "mymind-api not found at $API_DIR"
command -v surreal >/dev/null || die "surreal not on PATH"
command -v bun >/dev/null || die "bun not on PATH"

# --- teardown: kill only what we start -----------------------------------
PIDS=()
cleanup() {
  log "shutting down the stack…"
  for pid in "${PIDS[@]:-}"; do [[ -n "${pid:-}" ]] && kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# --- 1. SurrealDB (persistent) -------------------------------------------
mkdir -p "$SURREAL_DATA"
if surreal_health; then
  log "SurrealDB already up on :${SURREAL_PORT} — reusing"
else
  log "starting persistent SurrealDB on :${SURREAL_PORT} (rocksdb:$SURREAL_DATA)"
  surreal start --user "$SURREAL_USER" --pass "$SURREAL_PASS" \
    --bind "127.0.0.1:${SURREAL_PORT}" "rocksdb:$SURREAL_DATA" >/tmp/mymind_surreal.log 2>&1 &
  PIDS+=($!)
  for _ in $(seq 1 40); do surreal_health && break; sleep 0.5; done
  surreal_health || { cat /tmp/mymind_surreal.log >&2; die "SurrealDB failed to start"; }
fi

# --- 2. First-boot corpus import -----------------------------------------
if [[ "$(card_count)" -lt 1 ]]; then
  BACKUP="$(ls -t "$API_DIR"/backups/*.surql 2>/dev/null | head -1 || true)"
  [[ -n "$BACKUP" ]] || die "empty DB and no backup in $API_DIR/backups/*.surql"
  log "empty DB — importing corpus from $(basename "$BACKUP") (~46MB, a few seconds)"
  surreal import --endpoint "http://127.0.0.1:${SURREAL_PORT}" --user "$SURREAL_USER" \
    --pass "$SURREAL_PASS" --ns "$SURREAL_NS" --db "$SURREAL_DB" "$BACKUP" || die "import failed"
  log "setting local dev password on $DEV_EMAIL"
  echo "UPDATE $DEV_USER_ID SET pass = crypto::argon2::generate('$DEV_PASSWORD');" \
    | surreal sql --endpoint "http://127.0.0.1:${SURREAL_PORT}" --user "$SURREAL_USER" \
        --pass "$SURREAL_PASS" --ns "$SURREAL_NS" --db "$SURREAL_DB" --hide-welcome >/dev/null
fi
log "corpus ready: $(card_count "WHERE user_id = $DEV_USER_ID") cards for $DEV_EMAIL"

# --- 3. mymind-api -------------------------------------------------------
if api_health; then
  log "mymind-api already up on :${API_PORT} — reusing"
else
  log "starting mymind-api on :${API_PORT} → $SURREAL_URL"
  (
    cd "$API_DIR"
    PORT="$API_PORT" SURREAL_URL="$SURREAL_URL" SURREAL_NS="$SURREAL_NS" SURREAL_DB="$SURREAL_DB" \
      SURREAL_USER="$SURREAL_USER" SURREAL_PASS="$SURREAL_PASS" exec bun run src/index.ts
  ) >/tmp/mymind_api.log 2>&1 &
  PIDS+=($!)
  for _ in $(seq 1 40); do api_health && break; sleep 0.5; done
  api_health || { cat /tmp/mymind_api.log >&2; die "mymind-api failed to start"; }
fi
log "mymind-api healthy ✔  (logs → /tmp/mymind_api.log)"

# --- 4. Reflex frontend (foreground; blocks until Ctrl-C) ----------------
log "starting Reflex → http://localhost:${REFLEX_FRONTEND_PORT}  (API_BASE=$API_BASE)"
log "sign in as  $DEV_EMAIL / $DEV_PASSWORD"
export API_BASE
uv run reflex run --frontend-port "$REFLEX_FRONTEND_PORT" --backend-port "$REFLEX_BACKEND_PORT"
