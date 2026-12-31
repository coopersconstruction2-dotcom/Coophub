#!/data/data/com.termux/files/usr/bin/bash

cd ~/coop || exit 1
OUT="$HOME/coop/OFFICE_FILE_DISCOVERY.txt"

{
echo "===== COOP OFFICE FILE DISCOVERY ====="
date

echo
echo "===== OFFICE-RELATED PYTHON FILES ====="
find . -type f -name '*.py' \
  ! -path './.git/*' \
  | grep -Ei 'office|business|phone|hub|dashboard|platform|server' \
  | sort

echo
echo "===== EXACT EXPECTED FILES ====="
find . -type f \( \
  -name 'coop_office_phone_hub.py' -o \
  -name 'coop_business_platform.py' -o \
  -name 'server.py' \
\) -print

echo
echo "===== OFFICE API AND ROUTE REFERENCES ====="
grep -RInE 'office|business_platform|phone_hub|@app.route|@app.get|@app.post' \
  --include='*.py' \
  --exclude-dir='.git' \
  . 2>/dev/null | head -250

echo
echo "===== OFFICE HTML STRUCTURE ====="
grep -nE '<title|<h1|<h2|<section|<nav|fetch\(|webhookUrl|api/' \
  office/coop_office_pack.html public_office/index.html

echo
echo "===== DISCOVERY COMPLETE ====="
} > "$OUT" 2>&1

echo "Saved to: $OUT"
cat "$OUT"
