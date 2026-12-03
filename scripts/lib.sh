# Shared paths for the policy assistant start and stop scripts.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT/.run"
INDEX_DIR="$ROOT/storage"
API_HOST="${API_HOST:-127.0.0.1}"
API_PORT="${API_PORT:-8000}"
UI_HOST="${UI_HOST:-127.0.0.1}"
UI_PORT="${UI_PORT:-8501}"
API_URL="http://${API_HOST}:${API_PORT}"
UI_URL="http://${UI_HOST}:${UI_PORT}"

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
else
  PYTHON="$(command -v python3 || true)"
fi

listeners() {
  lsof -nP -iTCP:"$1" -sTCP:LISTEN -t 2>/dev/null || true
}

command_of() {
  ps -p "$1" -o command= 2>/dev/null || true
}

pid_matching() {
  local port="$1"
  local marker="$2"
  local pid
  for pid in $(listeners "$port"); do
    if [[ "$(command_of "$pid")" == *"$marker"* ]]; then
      echo "$pid"
      return 0
    fi
  done
}

daemonize() {
  local pidfile="$1"
  local logfile="$2"
  shift 2
  : > "$logfile"
  "$PYTHON" - "$ROOT" "$pidfile" "$logfile" "$@" <<'PY'
import os
import sys

root, pidfile, logfile, *cmd = sys.argv[1:]
intermediate = os.fork()
if intermediate > 0:
    os.waitpid(intermediate, 0)
    raise SystemExit(0)
os.setsid()
grandchild = os.fork()
if grandchild > 0:
    with open(pidfile, "w") as handle:
        handle.write(str(grandchild))
    os._exit(0)
os.chdir(root)
stdin = os.open(os.devnull, os.O_RDONLY)
os.dup2(stdin, 0)
os.close(stdin)
log = os.open(logfile, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
os.dup2(log, 1)
os.dup2(log, 2)
if log > 2:
    os.close(log)
os.execv(cmd[0], cmd)
PY
}

stop_pid() {
  local pid="$1"
  [[ -n "$pid" ]] || return 0
  if ! kill -0 "$pid" 2>/dev/null; then
    return 0
  fi
  kill "$pid" 2>/dev/null || true
  local _try
  for _try in 1 2 3 4 5 6 7 8 9 10; do
    if ! kill -0 "$pid" 2>/dev/null; then
      return 0
    fi
    sleep 0.3
  done
  kill -9 "$pid" 2>/dev/null || true
}

clear_vector_index() {
  if [[ ! -d "$INDEX_DIR" ]]; then
    echo "No vector index to delete"
    return 0
  fi
  rm -rf "$INDEX_DIR"
  echo "Deleted vector index"
}
