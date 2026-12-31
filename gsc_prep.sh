#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

DIR="$HOME/superbuddy71_deploy"
TOKEN="${1:-}"

cd "$DIR"
python3 "$HOME/coop/verify_ledger.py"
ls -la index.html sitemap.xml

if [ -z "$TOKEN" ]; then
  echo "No token passed. Usage: bash ~/coop/gsc_prep.sh <REAL_GOOGLE_TOKEN>"
  echo "Current meta tags:"
  grep -n "google-site-verification" index.html || echo "NONE"
  exit 0
fi

case "$TOKEN" in
  *PASTE* | *TOKEN* | *REAL* | *"<"* | *">"*)
    echo "ERROR: Looks like a placeholder, not a real Google verification token."
    exit 1
    ;;
esac

python3 - "$TOKEN" <<'PY'
import sys, re
token = sys.argv[1]
path = "index.html"
html = open(path, encoding="utf-8").read()
meta = f'  <meta name="google-site-verification" content="{token}" />'

html = re.sub(r'[ \t]*<meta name="google-site-verification"[^>]*>\n?', '', html)

if "<head>" not in html:
    raise SystemExit("ERROR: <head> not found in index.html")

html = html.replace("<head>", "<head>\n" + meta, 1)
open(path, "w", encoding="utf-8").write(html)
print("UPDATED index.html with verification meta tag.")
PY

grep -n "google-site-verification" index.html
echo "Next in GSC (URL prefix): https://coop-public-deploy.netlify.app/"
echo "Sitemap to submit after Verify: https://coop-public-deploy.netlify.app/sitemap.xml"
