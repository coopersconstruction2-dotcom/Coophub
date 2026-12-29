#!/usr/bin/env bash
set -euo pipefail

ROOT="$HOME/coop"
BACKUP_DIR="$ROOT/_backups/auto"
LOG_FILE="$ROOT/_backups/coop_autonomy.log"
LOCK_FILE="$ROOT/_backups/coop_autonomy.lock"
mkdir -p "$BACKUP_DIR"

ts() { date -u +"%Y-%m-%dT%H:%M:%SZ"; }

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[$(ts)] skip: another coop_autonomy tick is already running" >> "$LOG_FILE"
  exit 0
fi

on_err() {
  local code=$?
  echo "[$(ts)] ERROR exit=${code} (check $LOG_FILE)" >> "$LOG_FILE"
  if command -v termux-notification >/dev/null 2>&1; then
    termux-notification --title "Coop Autonomy Alert" --content "Tick failed (exit $code)" >/dev/null 2>&1 || true
  fi
}
trap on_err ERR

{
  echo "[$(ts)] starting tick"
  cd "$ROOT"

  # 1. SQLite integrity checks
  for db in coop.sqlite3 real_earnings.sqlite3 coop_worker.sqlite3; do
    [ -f "$ROOT/$db" ] || continue
    res=$(python3 -c "import sqlite3; print(sqlite3.connect('$ROOT/$db').execute('PRAGMA integrity_check;').fetchone()[0])")
    echo "[$(ts)] $db integrity: $res"
    [ "$res" = "ok" ]
  done

  # 2. Rotating snapshots (keep newest 10 per DB)
  STAMP=$(date +"%Y%m%d_%H%M%S")
  for db in coop.sqlite3 real_earnings.sqlite3; do
    [ -f "$ROOT/$db" ] && cp -f "$ROOT/$db" "$BACKUP_DIR/${db}.${STAMP}"
    ls -1t "$BACKUP_DIR/${db}."* 2>/dev/null | tail -n +11 | xargs -r rm -f
  done

  # 3. Preflight / smoke gate
  if [ -f "$ROOT/ops/coop_preflight.sh" ]; then
    bash "$ROOT/ops/coop_preflight.sh"
  else
    python3 -B -m unittest discover -s app/tests -p 'test_smoke.py' -q
  fi

  # 4. Queue hygiene summary (read-only)
  if [ -f "$ROOT/coop.sqlite3" ]; then
    python3 - <<'PY'
import sqlite3
con = sqlite3.connect("coop.sqlite3")
cur = con.cursor()
tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
if "payout_queue" in tables:
    rows = cur.execute("SELECT status, COUNT(*) FROM payout_queue GROUP BY status ORDER BY status").fetchall()
    print("payout_queue:", rows)
con.close()
PY
  fi

  echo "[$(ts)] tick complete"
} >> "$LOG_FILE" 2>&1
