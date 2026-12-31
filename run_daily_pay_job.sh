#!/data/data/com.termux/files/usr/bin/bash
TS=$(date -Iseconds)
{
  echo "=========================================="
  echo "RUN AT: $TS"
  python3 /data/data/com.termux/files/home/coop/daily_pay_push.py
} >> /data/data/com.termux/files/home/coop/daily_pay.log 2>&1
