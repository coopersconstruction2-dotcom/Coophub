#!/usr/bin/env bash
set -euo pipefail
LEDGER="$HOME/coop_work/coop_all_in_one_stage/enterprise/payout_reconciliation_template.csv"
ENTRY_ID="${1:?entry_id required}"
ORG="${2:?org_slug required}"
LANE="${3:?lane required}"
AMT="${4:?amount_usd required}"
RAIL="${5:?rail required}"
TX_REF="${6:?tx_reference required}"
NOTES="${7:-pilot}"

awk -v a="$AMT" 'BEGIN { if (a+0 <= 0) exit 1 }' || { echo "Amount must be > 0"; exit 1; }
printf "%s,%s,%s,%.2f,%s,%s,verified_cashed_out,%s\n" \
  "$ENTRY_ID" "$ORG" "$LANE" "$AMT" "$RAIL" "$TX_REF" "$NOTES" >> "$LEDGER"
echo "Logged $ENTRY_ID ($AMT via $RAIL)"
