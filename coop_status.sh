#!/usr/bin/env bash
echo "=== PROCESSES ==="
ps -A -o pid,args | grep -E "10627|14760|15530|18363|31484|booking_pay_app|cloudflared|server\.py|flask" | grep -v grep
echo "=== HEALTH ==="
printf "8772:/ -> " && curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8772/
printf "8086:/health -> " && curl -s http://127.0.0.1:8086/health && echo ""
printf "8790:/ -> " && curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8790/
