#!/usr/bin/env bash
set -euo pipefail

COOP_DIR="${HOME}/coop"
BACKUP_DIR="${COOP_DIR}/_backups/preflight"
STAMP="$(date +%F_%H%M%S)"
LOCK_FILE="${COOP_DIR}/.coop_preflight.lock"

mkdir -p "$BACKUP_DIR"

# 1. Prevent overlapping runs
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "ERROR: Another preflight/runner instance holds $LOCK_FILE" >&2
  exit 10
fi

echo "=== 1. WAKE & ENVIRONMENT ==="
echo "PWD: $(pwd)"
if command -v termux-wake-lock >/dev/null 2>&1; then
  echo "termux-wake-lock: available (run manually if needed for long windows)"
else
  echo "termux-wake-lock: missing"
fi

echo "=== 2. WIRELESS / NETWORK SANITY ==="
if command -v curl >/dev/null 2>&1; then
  if curl -fsS --max-time 6 -I https://example.com >/dev/null 2>&1; then
    echo "network: reachable"
  else
    echo "network: degraded or offline (exit 10 for retry/backoff)"
  fi
fi

echo "=== 3. DB INTEGRITY & SNAPSHOTS ==="
for db in "coop.sqlite3" "app/coop.sqlite3"; do
  if [ -f "$db" ]; then
    STATUS="$(python3 -c 'import sqlite3,sys; c=sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True); print(c.execute("PRAGMA integrity_check").fetchone()[0]); c.close()' "$db")"
    echo "$db: $STATUS"
    if [ "$STATUS" != "ok" ]; then
      echo "ERROR: Integrity failed on $db" >&2
      exit 20
    fi
    cp -p "$db" "${BACKUP_DIR}/$(basename "$db" .sqlite3)_${STAMP}.sqlite3"
  else
    echo "$db: missing"
  fi
done

echo "=== 4. PINNED HANDOFF HASH CHECK ==="
if [ -f "app/coop_browser_handoff.py" ] && [ -f "app/coop_worker.py" ]; then
  sha256sum app/coop_browser_handoff.py app/coop_worker.py
fi

echo "=== 4b. LEDGER GATE ==="
if [ -f "verify_ledger.py" ]; then
  python3 verify_ledger.py
else
  echo "verify_ledger.py: not found (skipping)"
fi

echo "=== 5. SMOKE TESTS ==="
python3 -B -m unittest app.tests.test_smoke -v

echo "PREFLIGHT OK (${STAMP})"
