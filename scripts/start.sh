#!/usr/bin/env bash
set -euo pipefail

API_PORT="${API_PORT:-8000}"
PORT="${PORT:-8501}"

uv run uvicorn src.api.app:app --host 127.0.0.1 --port "$API_PORT" &
API_PID=$!

cleanup() {
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd frontend
DRIFTMAP_BACKEND_URL="${DRIFTMAP_BACKEND_URL:-http://127.0.0.1:$API_PORT}" \
  npm run start -- --hostname 0.0.0.0 --port "$PORT"
