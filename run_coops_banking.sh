#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/coop"
: "${COOP_WEBHOOK_PORT:=5055}"
: "${COOP_WEBHOOK_SECRET:?Set COOP_WEBHOOK_SECRET before starting Coops Banking}"

SESSION="coops_banking"
if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "Session '$SESSION' is already running. Attach with: tmux attach -t $SESSION"
  exit 0
fi

LOG_FILE="${TMPDIR:-$HOME/coop}/coops_banking.log"
tmux new-session -d -s "$SESSION" \
  "COOP_WEBHOOK_PORT='$COOP_WEBHOOK_PORT' COOP_WEBHOOK_SECRET='$COOP_WEBHOOK_SECRET' python3 webhook_reconciler.py 2>&1 | tee -a '$LOG_FILE'"

echo "Started '$SESSION' on 127.0.0.1:${COOP_WEBHOOK_PORT}"
echo "Logs: $LOG_FILE"
