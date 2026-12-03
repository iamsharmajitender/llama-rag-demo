#!/usr/bin/env bash
# Stop the policy API and the chat window, then delete the vector index.
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

stop_matching() {
  local name="$1"
  local port="$2"
  local marker="$3"
  local pid_file="$4"
  local stopped=0
  local pid

  if [[ -f "$pid_file" ]]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      stop_pid "$pid"
      echo "Stopped $name ($pid)"
      stopped=1
    fi
    rm -f "$pid_file"
  fi

  for pid in $(listeners "$port"); do
    if [[ "$(command_of "$pid")" == *"$marker"* ]]; then
      stop_pid "$pid"
      echo "Stopped $name ($pid)"
      stopped=1
    fi
  done

  if [[ "$stopped" -eq 0 ]]; then
    echo "$name is not running"
  fi
}

stop_matching "API" "$API_PORT" "api.app:app" "$RUN_DIR/api.pid"
stop_matching "chat" "$UI_PORT" "bot/app.py" "$RUN_DIR/ui.pid"
clear_vector_index
