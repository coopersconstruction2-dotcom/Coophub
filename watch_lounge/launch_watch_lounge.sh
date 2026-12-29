#!/data/data/com.termux/files/usr/bin/bash
set -u

DIR="$HOME/coop/watch_lounge"
LOCKDIR="$DIR/.launch.lock"
LOGFILE="$DIR/watch_lounge.log"
PIDFILE="$DIR/watch_lounge.pid"

cd "$DIR" || exit 1

# Prevent duplicate runs if already locked or still alive
if ! mkdir "$LOCKDIR" 2>/dev/null; then
  if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [skip] Watch Lounge already running (PID $(cat "$PIDFILE"))" >> "$LOGFILE"
    exit 0
  else
    rm -rf "$LOCKDIR"
    mkdir "$LOCKDIR" 2>/dev/null || exit 0
  fi
fi

cleanup() {
  rm -rf "$LOCKDIR"
}
trap cleanup EXIT

echo "$(date '+%Y-%m-%d %H:%M:%S') [start] Watch Lounge hourly check" >> "$LOGFILE"

# Launch across-the-board check if script/server is present
if [ -f "$DIR/watch_lounge.py" ]; then
  nohup python3 "$DIR/watch_lounge.py" >> "$LOGFILE" 2>&1 &
  echo $! > "$PIDFILE"
elif [ -f "$DIR/run.sh" ]; then
  nohup bash "$DIR/run.sh" >> "$LOGFILE" 2>&1 &
  echo $! > "$PIDFILE"
else
  echo "$(date '+%Y-%m-%d %H:%M:%S') [warn] No watch_lounge.py or run.sh found in $DIR" >> "$LOGFILE"
fi
