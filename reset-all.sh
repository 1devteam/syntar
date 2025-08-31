#!/bin/bash
set -e

BACKEND_DIR="/home/inmoa/syntar/my-build_extracted"
FRONTEND_DIR="/home/inmoa/syntar/control-panel"

echo "🔎 Killing backend (8000) and frontend (3000)..."
for PORT in 8000 3000; do
  PID=$(lsof -t -i:$PORT || true)
  if [ -n "$PID" ]; then
    echo "🛑 Killing PID $PID on port $PORT"
    kill -9 $PID
    sleep 1
  else
    echo "✅ No process on port $PORT"
  fi
done

echo "🚀 Starting backend..."
cd "$BACKEND_DIR"
uvicorn syntar:app --reload --host 0.0.0.0 --port 8000 &
sleep 2

echo "🚀 Starting frontend..."
cd "$FRONTEND_DIR"
npm run dev &
sleep 2

echo "✅ Both backend (8000) and frontend (3000) restarted"
