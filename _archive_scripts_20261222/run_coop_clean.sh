#!/data/data/com.termux/files/usr/bin/bash
set -u

APP_DIR="$HOME/coop/app"
OUT_DIR="$HOME/coop/output"
LOG_FILE="$OUT_DIR/coop_clean_loop.log"
mkdir -p "$OUT_DIR"

if command -v termux-wake-lock >/dev/null 2>&1; then
  termux-wake-lock
fi

{
  echo "=== COOP CLEAN CYCLE START: $(date -Iseconds) ==="
  cd "$APP_DIR" && python3 "$APP_DIR/coop_self_diagnostic.py"
  python3 "$HOME/coop/jobs/track_opportunities.py" list
  echo "=== COOP CLEAN CYCLE END (rc=$?): $(date -Iseconds) ==="
} >> "$LOG_FILE" 2>&1
