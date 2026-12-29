# Coops Banking

Local-first payout staging, HMAC-verified webhook ingestion, and reconciliation tooling for **Coop** (Dallas / DFW, Central Time).

## Ledger Boundary
- `coop.sqlite3` (`payout_queue`, `payout_audit_log`, `webhook_events`) is strictly for **staging and reconciliation**.
- No customer funds are held in local databases.
- No FDIC or NCUA claims are made without explicit partner-bank or credit-union approval.

## Key Files
- `webhook_reconciler.py` — Flask webhook listener with HMAC-SHA256 verification, deduplication, and `cashout_ref` settlement gating.
- `reconcile_check.py` — CLI audit checking status counts, `settled` rows missing `cashout_ref`, and duplicate `idempotency_key` entries.
- `docs/branch_brief.md` — DFW branch & treasury positioning brief.
- `docs/funds_flow_memo.md` — Funds-flow and affiliate/CUSO separation notes.
- `docs/partner_intake.md` — Partner-bank / credit-union intake sheet.

## Quick Commands
```bash
export COOP_WEBHOOK_SECRET="replace-with-strong-secret"
python3 reconcile_check.py
bash run_coops_banking.sh
cd ~/coop && bash -n run_coops_banking.sh && ls -la README.md run_coops_banking.sh
cd ~/coop && cat <<'EOF' > status_coops.sh
#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/coop"
PORT="${COOP_WEBHOOK_PORT:-5055}"
SESSION="coops_banking"

echo "=== TMUX SESSION ==="
if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "$SESSION: RUNNING"
else
  echo "$SESSION: STOPPED"
fi

echo -e "\n=== PORT CHECK ==="
if python3 - <<'PY' "$PORT"
import socket, sys
port = int(sys.argv[1])
try:
    s = socket.create_connection(("127.0.0.1", port), 0.5)
    s.close()
    print(f"127.0.0.1:{port}: OPEN")
    sys.exit(0)
except OSError:
    print(f"127.0.0.1:{port}: CLOSED")
    sys.exit(0)
PY
then :; fi

echo -e "\n=== RECENT LOGS ==="
LOG_FILE="${TMPDIR:-$HOME/coop}/coops_banking.log"
if [ -f "$LOG_FILE" ]; then
  tail -n 15 "$LOG_FILE"
else
  echo "No log file at $LOG_FILE"
fi

echo -e "\n=== RECONCILE CHECK ==="
python3 reconcile_check.py || true
