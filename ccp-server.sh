#!/data/data/com.termux/files/usr/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="$ROOT/.venv/bin/python"
PID="/tmp/ccp-release.pid"
LOG="$ROOT/backend-release.log"

case "${1:-start}" in
  start)
    test -x "$PY" || {
      echo "Virtualenv RELEASE belum dibuat."
      exit 1
    }
    mkdir -p "$ROOT/backend/exports" "$ROOT/backend/temp_clips"
    cd "$ROOT"
    PYTHONPATH="$ROOT" "$PY" -c 'import uvicorn,fastapi,backend.main'
    nohup env PYTHONPATH="$ROOT" "$PY" -m uvicorn backend.main:app \
      --host 0.0.0.0 --port 8000 >>"$LOG" 2>&1 </dev/null &
    echo $! > "$PID"
    echo "RELEASE backend dimulai: PID $(cat "$PID")"
    ;;
  stop)
    if test -s "$PID"; then
      kill "$(cat "$PID")" 2>/dev/null || true
      rm -f "$PID"
      echo "RELEASE backend dihentikan."
    fi
    ;;
  status)
    if test -s "$PID" && kill -0 "$(cat "$PID")" 2>/dev/null; then
      echo "RUNNING"
    else
      echo "STOPPED"
    fi
    ;;
  logs)
    tail -n 80 "$LOG"
    ;;
  *)
    echo "Gunakan: ./ccp-server.sh start|stop|status|logs"
    exit 2
    ;;
esac
