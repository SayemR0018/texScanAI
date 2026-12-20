#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
for attempt in {1..60}; do
  kill -0 "$api"
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
    exit
  fi
  sleep 1
done
echo "Local API failed to start" >&2
exit 1
