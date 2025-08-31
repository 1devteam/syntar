#!/bin/bash
set -e

APP_DIR="/home/inmoa/syntar/my-build_extracted"

echo "🔎 Checking for process on port 8000..."
PID=$(lsof -t -i:8000 || true)

if [ -n "$PID" ]; then
  echo "🛑 Killing existing process (PID $PID)"
  kill -9 $PID
  sleep 1
else
  echo "✅ No existing process found on port 8000"
fi

echo "🚀 Starting backend..."
cd "$APP_DIR"
uvicorn syntar:app --reload --host 0.0.0.0 --port 8000
