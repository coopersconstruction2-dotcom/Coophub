#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

LOG_DIR="$HOME/coop/logs"
mkdir -p "$LOG_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="$LOG_DIR/hourly_${STAMP}.log"
LOCK_FILE="$HOME/coop/.hourly_coop.lock"
EXPIRY_FILE="$HOME/coop/.hourly_expiry"

if [ ! -f "$EXPIRY_FILE" ]; then
  echo "$(( $(date +%s) + 30 * 86400 ))" > "$EXPIRY_FILE"
fi
EXPIRY_EPOCH="$(cat "$EXPIRY_FILE")"

exec 9>"$LOCK_FILE"
flock -n 9 || { echo "Already running" >> "$LOG"; exit 0; }

{
  echo "=== Coop Hourly Run: $STAMP ==="
  if [ "$(date +%s)" -gt "$EXPIRY_EPOCH" ]; then
    echo "30-day window reached; stopping."
    exit 0
  fi

  # 1. Ledger & deploy files check
  python3 "$HOME/coop/verify_ledger.py"
  ls -la "$HOME/superbuddy71_deploy/index.html" "$HOME/superbuddy71_deploy/sitemap.xml"

  # 2. Check live web app (no fake GSC token injected)
  curl -fsS -I "https://coop-public-deploy.netlify.app/" | head -n 5 || true

  # 3. Ensure local services/apps are up (replace ports/commands with your actual apps)
  for port in 8090 8765 8766 8788; do
    if ! ss -ltn 2>/dev/null | grep -q ":${port} "; then
      echo "Port $port not listening (start your service for $port here)"
    else
      echo "Port $port OK"
    fi
  done
} >> "$LOG" 2>&1
echo "Wrote log: $LOG"
