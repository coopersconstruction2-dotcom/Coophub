#!/usr/bin/env bash
set -euo pipefail
cd "$HOME/coop"
OUT="$HOME/coops_banking_backup_$(date +%F_%H%M).tar.gz"
tar -czf "$OUT" \
  --exclude='__pycache__' \
  coop.sqlite3 webhook_reconciler.py reconcile_check.py README.md run_coops_banking.sh docs/
ls -lh "$OUT"
