#!/usr/bin/env bash
# TruthChain launcher — spawns 3 backend nodes + frontend dev server.
# Works on macOS/Linux and on Windows via Git Bash / MSYS / WSL.

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

kill_port() {
  local port=$1
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids=$(lsof -ti tcp:"$port" 2>/dev/null || true)
    if [ -n "$pids" ]; then
      echo "Killing existing process(es) on port $port: $pids"
      kill -9 $pids 2>/dev/null || true
    fi
  elif command -v netstat >/dev/null 2>&1; then
    # Windows (Git Bash) fallback
    for pid in $(netstat -ano 2>/dev/null | grep ":$port " | awk '{print $5}' | sort -u); do
      if [ -n "$pid" ] && [ "$pid" != "0" ]; then
        echo "Killing PID $pid on port $port"
        taskkill //F //PID "$pid" >/dev/null 2>&1 || true
      fi
    done
  fi
}

for p in 8001 8002 8003; do kill_port "$p"; done

cd "$ROOT_DIR/backend"

# Create venv if missing
if [ ! -d "venv" ]; then
  echo "Creating Python venv…"
  python -m venv venv
fi

# Activate venv (cross-platform)
if [ -f "venv/Scripts/activate" ]; then
  # Windows
  # shellcheck disable=SC1091
  source venv/Scripts/activate
  PY=python
else
  # shellcheck disable=SC1091
  source venv/bin/activate
  PY=python
fi

echo "Installing Python dependencies…"
$PY -m pip install --quiet --upgrade pip
$PY -m pip install --quiet -r requirements.txt

echo "Launching 3 TruthChain nodes…"
NODE_PORT=8001 PEERS="http://localhost:8002,http://localhost:8003" \
  $PY -m uvicorn node:app --host 0.0.0.0 --port 8001 &
NODE1_PID=$!

NODE_PORT=8002 PEERS="http://localhost:8001,http://localhost:8003" \
  $PY -m uvicorn node:app --host 0.0.0.0 --port 8002 &
NODE2_PID=$!

NODE_PORT=8003 PEERS="http://localhost:8001,http://localhost:8002" \
  $PY -m uvicorn node:app --host 0.0.0.0 --port 8003 &
NODE3_PID=$!

cleanup() {
  echo "Shutting down TruthChain…"
  kill $NODE1_PID $NODE2_PID $NODE3_PID 2>/dev/null || true
}
trap cleanup EXIT INT TERM

sleep 2

cd "$ROOT_DIR/frontend"
if [ ! -d "node_modules" ]; then
  echo "Installing frontend dependencies…"
  npm install
fi

echo "Starting frontend dev server at http://localhost:5173"
npm run dev
