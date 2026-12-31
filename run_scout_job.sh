#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

termux-wake-lock
cd /data/data/com.termux/files/home/coop
/data/data/com.termux/files/usr/bin/python3 /data/data/com.termux/files/home/coop/coop_scheduled_scout.py \
  >> /data/data/com.termux/files/home/coop/coop_scout_job.log 2>&1
