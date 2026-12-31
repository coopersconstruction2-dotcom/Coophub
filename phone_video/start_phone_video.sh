#!/data/data/com.termux/files/usr/bin/bash

if curl -sf http://127.0.0.1:8790/health >/dev/null 2>&1; then
  echo "phone_video already healthy on 127.0.0.1:8790; skipping duplicate launch"
  exit 0
fi

set -e

cd "$(dirname "$0")"
mkdir -p logs

termux-wake-lock
nohup python3 server.py >> logs/phone_video.log 2>&1 &
PID=$!
echo "$PID" > logs/phone_video.pid

sleep 1
echo "Coop Free Phone & Video Calls started (PID: $PID) on http://127.0.0.1:8790"
