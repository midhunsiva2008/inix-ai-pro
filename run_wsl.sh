#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -x "$SCRIPT_DIR/.venv/bin/python" ]; then
  PY="$SCRIPT_DIR/.venv/bin/python"
elif [ -x "$HOME/NEXA-AI/.venv/bin/python" ]; then
  PY="$HOME/NEXA-AI/.venv/bin/python"
else
  echo "No Python virtual environment found."
  exit 1
fi

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8001}"
echo "Starting INIX AI Pro at http://${HOST}:${PORT}/app/"
exec "$PY" -m uvicorn backend.main:app --host "$HOST" --port "$PORT"
