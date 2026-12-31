#!/usr/bin/env bash
set -euo pipefail

REPO="$HOME/coop_work/coop_all_in_one_stage"
OUTREACH="$HOME/coop_work/outreach"
BACKUP="$HOME/coop_backups/2026-12-25/outreach_latest"

echo "=== Repo Status ==="
git -C "$REPO" status -s
git -C "$REPO" log -n 3 --oneline

echo "=== Required Files ==="
for f in OFFER.md PITCH.md index.html enterprise/log_verified_payout.sh enterprise/payout_reconciliation_template.csv; do
  test -e "$REPO/$f" && echo "OK: $f" || echo "MISSING: $f"
done

echo "=== Outreach Scripts ==="
ls -lh "$OUTREACH"

echo "=== Verified Payouts ==="
awk -F, 'NR>1 && $7=="verified_cashed_out" {sum+=$4; n++} END {printf "Count: %d | Total: $%.2f\n", n, sum+0}' \
  "$REPO/enterprise/payout_reconciliation_template.csv"

echo "=== Backup Snapshot ==="
ls -lh "$BACKUP"
