#!/data/data/com.termux/files/usr/bin/bash

cd ~/coop || exit 1

OUT="$HOME/coop/OFFICE_INSPECTION_RESULTS.txt"

{
echo "===== COOP OFFICE INSPECTION ====="
date

echo
echo "===== OFFICE FILES ====="
ls -lh office/coop_office_pack.html public_office/index.html

echo
echo "===== OFFICE API CONNECTIONS ====="
grep -nE 'fetch\(|/api/|localhost|8085' \
office/coop_office_pack.html public_office/index.html

echo
echo "===== OFFICE PHONE HUB ====="
grep -nE 'route|def |@app|sqlite|api/' \
app/coop_office_phone_hub.py

echo
echo "===== BUSINESS PLATFORM ====="
grep -nE 'route|def |@app|sqlite|api/' \
app/coop_business_platform.py

echo
echo "===== INSPECTION COMPLETE ====="
} > "$OUT" 2>&1

echo "Inspection saved:"
echo "$OUT"
echo
cat "$OUT"
