#!/data/data/com.termux/files/usr/bin/bash
set -u

ROOT="$HOME/coop"
DIR="$ROOT/watch_lounge"
DB="$DIR/lounge.db"
ENGINE="$DIR/rotate_catalog.py"
LOG="$DIR/rotation_cron.log"
STAMP="$(date +%Y%m%d_%H%M%S)"

echo "===== WATCH LOUNGE ROTATION SETUP ====="

# Verify existing files before changing anything.
if [ ! -f "$DB" ] || [ ! -f "$ENGINE" ]; then
  echo "STOP: Existing database or rotation engine is missing."
  exit 1
fi

# Back up existing database, schedule files and crontab.
cp "$DB" "$DB.backup_$STAMP"
[ -f "$DIR/lounge_rotation_catalog.csv" ] && \
  cp "$DIR/lounge_rotation_catalog.csv" "$DIR/lounge_rotation_catalog.csv.backup_$STAMP"
[ -f "$DIR/lounge_rotation_status.json" ] && \
  cp "$DIR/lounge_rotation_status.json" "$DIR/lounge_rotation_status.json.backup_$STAMP"

if command -v crontab >/dev/null 2>&1; then
  crontab -l > "$DIR/crontab.backup_$STAMP" 2>/dev/null || true
else
  echo "STOP: crontab is unavailable; no scheduler changes made."
  exit 1
fi

# Run the existing rotation engine once.
echo
echo "===== RUNNING EXISTING ROTATION ENGINE ====="
python3 "$ENGINE" > "$DIR/rotation_first_run.json" 2> "$DIR/rotation_error.log"
RC=$?

if [ "$RC" -ne 0 ]; then
  echo "Rotation engine failed. See $DIR/rotation_error.log"
  exit 1
fi

# Preserve all existing cron jobs; add rotation only if absent.
TMP="$DIR/crontab.new"
crontab -l 2>/dev/null > "$TMP" || true

JOB="0 * * * * $PREFIX/bin/python $ENGINE >> $LOG 2>&1"

if ! grep -Fq "$ENGINE" "$TMP"; then
  printf '%s\n' "$JOB" >> "$TMP"
  crontab "$TMP" || {
    echo "Rotation ran once, but hourly cron installation failed."
    exit 1
  }
fi

# Start Termux cron daemon if available and not already running.
if command -v crond >/dev/null 2>&1; then
  if ! pgrep -x crond >/dev/null 2>&1; then
    nohup crond > "$DIR/crond.log" 2>&1 &
    sleep 2
  fi
fi

echo
echo "===== INSTALLED CRON JOBS ====="
crontab -l

echo
echo "===== ROTATION SUMMARY ====="
python3 - <<'PY'
import sqlite3, json
p="watch_lounge/lounge.db"
c=sqlite3.connect("file:"+p+"?mode=ro",uri=True)
for r in c.execute("""
 SELECT status, COUNT(*), MAX(updated_at)
 FROM catalog_rotation GROUP BY status ORDER BY status
"""):
 print(r)

r=c.execute("""
 SELECT COUNT(*), COUNT(DISTINCT title), COUNT(DISTINCT watch_url)
 FROM catalog_rotation
""").fetchone()
print("TOTAL / UNIQUE TITLES / UNIQUE VIDEO URLS:",r)

print("RIGHTS LABELS:")
for r in c.execute("""
 SELECT rights_status, COUNT(*)
 FROM catalog_rotation GROUP BY rights_status
"""):
 print(r)

c.close()
PY

echo
echo "===== ROTATION STATUS FILE ====="
if [ -f "$DIR/lounge_rotation_status.json" ]; then
  python3 - <<'PY'
import json
p="watch_lounge/lounge_rotation_status.json"
d=json.load(open(p))
for k in ("checked_at_utc","total_titles","active_count","upcoming_count","archived_count"):
 print(k+":",d.get(k))
PY
fi

echo
echo "===== CRON DAEMON ====="
pgrep -af crond || echo "Cron daemon not confirmed running."

echo
echo "===== RESULT ====="
echo "Existing database backed up."
echo "Existing rotation engine executed."
echo "Hourly rotation job installed if cron accepted it."
echo "Movie URLs and rights labels were NOT altered."
echo "Review logs: $LOG"
