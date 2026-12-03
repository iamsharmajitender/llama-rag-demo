#!/usr/bin/env bash
# Start the policy API and the chat window.
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

if [[ -z "$PYTHON" || ! -x "$PYTHON" ]]; then
  echo "Python not found. Create .venv and install the dependencies first." >&2
  exit 1
fi

mkdir -p "$RUN_DIR"

start_api() {
  local existing
  existing="$(pid_matching "$API_PORT" "api.app:app" || true)"
  if [[ -n "$existing" ]]; then
    echo "$existing" > "$RUN_DIR/api.pid"
    echo "API already running at $API_URL"
    return 0
  fi
  if [[ -n "$(listeners "$API_PORT")" ]]; then
    echo "Port $API_PORT is already in use. Stop that process or set API_PORT." >&2
    exit 1
  fi

  echo "Starting API at $API_URL"
  daemonize "$RUN_DIR/api.pid" "$RUN_DIR/api.log" \
    "$PYTHON" -m uvicorn api.app:app --host "$API_HOST" --port "$API_PORT"

  local _try
  for _try in $(seq 1 180); do
    if curl -sf -o /dev/null "$API_URL/docs"; then
      echo "API is ready"
      return 0
    fi
    if ! kill -0 "$(cat "$RUN_DIR/api.pid")" 2>/dev/null; then
      echo "API exited. Last log lines:" >&2
      tail -n 40 "$RUN_DIR/api.log" >&2 || true
      exit 1
    fi
    sleep 1
  done
  echo "API did not become ready. See $RUN_DIR/api.log" >&2
  exit 1
}

start_ui() {
  local existing
  existing="$(pid_matching "$UI_PORT" "bot/app.py" || true)"
  if [[ -n "$existing" ]]; then
    echo "$existing" > "$RUN_DIR/ui.pid"
    echo "Chat already running at $UI_URL"
    return 0
  fi
  if [[ -n "$(listeners "$UI_PORT")" ]]; then
    echo "Port $UI_PORT is already in use. Stop that process or set UI_PORT." >&2
    exit 1
  fi

  echo "Starting chat at $UI_URL"
  POLICY_API_URL="$API_URL" daemonize "$RUN_DIR/ui.pid" "$RUN_DIR/ui.log" \
    "$PYTHON" -m chainlit run bot/app.py \
    --host "$UI_HOST" \
    --port "$UI_PORT" \
    --headless

  local _try
  for _try in $(seq 1 60); do
    if curl -sf -o /dev/null "$UI_URL"; then
      echo "Chat is ready"
      return 0
    fi
    if ! kill -0 "$(cat "$RUN_DIR/ui.pid")" 2>/dev/null; then
      echo "Chat exited. Last log lines:" >&2
      tail -n 40 "$RUN_DIR/ui.log" >&2 || true
      exit 1
    fi
    sleep 1
  done
  echo "Chat did not become ready. See $RUN_DIR/ui.log" >&2
  exit 1
}

start_api
start_ui

if command -v open >/dev/null 2>&1; then
  open "$UI_URL" >/dev/null 2>&1 || true
fi

echo "Policy assistant is running"
echo "  API   $API_URL"
echo "  Chat  $UI_URL"
echo "Stop it with scripts/stop.sh"
