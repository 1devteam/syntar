#!/bin/bash
set -e

APP_DIR="/home/inmoa/syntar/control-panel"

echo "🔎 Checking for process on port 3000..."
PID=$(lsof -t -i:3000 || true)

if [ -n "$PID" ]; then
  echo "🛑 Killing existing process (PID $PID)"
  kill -9 $PID
  sleep 1
else
  echo "✅ No existing process found on port 3000"
fi

echo "🚀 Starting frontend..."
cd "$APP_DIR"
npm run dev
