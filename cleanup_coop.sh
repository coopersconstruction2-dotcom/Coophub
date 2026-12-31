#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

COOP_DIR="$HOME/coop"
EXECUTE=0
RESET_DB=0

for arg in "$@"; do
  case "$arg" in
    --execute) EXECUTE=1 ;;
    --reset-db) RESET_DB=1 ;;
    *)
      echo "Unknown flag: $arg"
      echo "Usage: $0 [--execute] [--reset-db]"
      exit 1
      ;;
  esac
done

echo "Target directory: $COOP_DIR"
echo "Mode: $([ "$EXECUTE" -eq 1 ] && echo 'EXECUTE' || echo 'DRY-RUN (no files deleted)')"
echo "Reset SQLite DBs: $([ "$RESET_DB" -eq 1 ] && echo 'YES' || echo 'NO')"
echo "---"

# 1. Running Coop background processes
PIDS=$(pgrep -f "python.*(COOP_MASTER|coop_scout|coop_dispatcher)\.py" || true)
if [ -n "$PIDS" ]; then
  echo "Matching Coop processes:"
  ps -p "$PIDS" -o pid,args || true
  if [ "$EXECUTE" -eq 1 ]; then
    kill $PIDS || true
    echo "Stopped matching Coop processes."
  fi
else
  echo "No running Coop Python processes found."
fi

# 2. Stray / partial files in ~/coop
STRAY_FILES=(
  "$COOP_DIR/ECTURE.md"
  "$COOP_DIR/ispatcher.py"
  "$COOP_DIR/r.py"
)

for f in "${STRAY_FILES[@]}"; do
  if [ -e "$f" ]; then
    echo "Found stray file: $f"
    if [ "$EXECUTE" -eq 1 ]; then
      rm -f "$f"
      echo "  Deleted $f"
    fi
  fi
done

# 3. Optional SQLite database reset (*.sqlite3, *-wal, *-shm, *-journal)
if [ "$RESET_DB" -eq 1 ]; then
  shopt -s nullglob
  DB_FILES=("$COOP_DIR"/*.sqlite3 "$COOP_DIR"/*.sqlite3-wal "$COOP_DIR"/*.sqlite3-shm "$COOP_DIR"/*.sqlite3-journal)
  if [ "${#DB_FILES[@]}" -gt 0 ]; then
    for db in "${DB_FILES[@]}"; do
      echo "SQLite artifact: $db"
      if [ "$EXECUTE" -eq 1 ]; then
        rm -f "$db"
        echo "  Deleted $db"
      fi
    done
  else
    echo "No SQLite database files found in $COOP_DIR."
  fi
fi

echo "---"
if [ "$EXECUTE" -eq 0 ]; then
  echo "Dry-run complete. Re-run with --execute to apply changes (add --reset-db to also wipe local SQLite DBs)."
else
  echo "Cleanup complete."
fi
