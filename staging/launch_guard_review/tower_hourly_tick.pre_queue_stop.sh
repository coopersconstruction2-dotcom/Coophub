#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd /data/data/com.termux/files/home/coop

exec 9>.hourly_coop.lock
flock -n 9 || exit 0

ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
{
  echo "=== TICK $ts ==="
  python3 coop_launch.py verify Coop || true
  python3 coop_launch.py dispatch-hourly
  python3 coop_launch.py drain-outbox dry-run 48 || true
} >> launch_hourly.log 2>&1
