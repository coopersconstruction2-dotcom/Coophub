#!/data/data/com.termux/files/usr/bin/bash
set -e

cd "$(dirname "$0")"
mkdir -p logs

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "cloudflared is not installed yet. Install it with: pkg install cloudflared"
  exit 1
fi

if [ -f logs/tunnel_8790.pid ]; then
  OLD_PID=$(cat logs/tunnel_8790.pid)
  kill "$OLD_PID" 2>/dev/null || true
fi

: > logs/tunnel_8790.log
termux-wake-lock
nohup cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8790 >> logs/tunnel_8790.log 2>&1 &
PID=$!
echo "$PID" > logs/tunnel_8790.pid

echo "Starting public HTTPS tunnel for Coop Free Phone & Video Calls (PID: $PID)..."
for i in $(seq 1 15); do
  PUBLIC_URL=$(grep -oE 'https://[a-zA-Z0-9.-]+\.trycloudflare\.com' logs/tunnel_8790.log | head -n 1 || true)
  if [ -n "$PUBLIC_URL" ]; then
    echo "$PUBLIC_URL" > logs/public_url_8790.txt
    echo "LIVE PUBLIC URL: $PUBLIC_URL"
    exit 0
  fi
  sleep 1
done

echo "Tunnel started (PID: $PID), check logs/tunnel_8790.log for URL."
