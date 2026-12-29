#!/usr/bin/env bash
set -euo pipefail
cd ~/coop || exit 1
LOG_FILE="cloudflared_live.log"

if ! command -v cloudflared >/dev/null 2>&1; then
  pkg update -y && pkg install cloudflared -y
fi

rm -f "$LOG_FILE"
cloudflared tunnel --url http://127.0.0.1:8788 > "$LOG_FILE" 2>&1 &
TUNNEL_PID=$!

LIVE_URL=""
for i in $(seq 1 25); do
  LIVE_URL=$(grep -Eo 'https://[a-zA-Z0-9.-]+\.trycloudflare\.com' "$LOG_FILE" | head -n 1 || true)
  [ -n "$LIVE_URL" ] && break
  sleep 1
done

if [ -z "$LIVE_URL" ]; then
  echo "Tunnel did not return a URL yet. Log output:"
  cat "$LOG_FILE"
  kill "$TUNNEL_PID" 2>/dev/null || true
  exit 1
fi

echo "LIVE GLOBAL URL: $LIVE_URL"
echo "$LIVE_URL" > ~/coop/live_public_url.txt
command -v termux-clipboard-set >/dev/null 2>&1 && printf "%s" "$LIVE_URL" | termux-clipboard-set
wait "$TUNNEL_PID"
