#!/data/data/com.termux/files/usr/bin/bash
# ==============================================================================
# Coop's Free Phone & HD Video Call — Termux Launch & Verification Helper
# Read-only asset check + ready-to-copy launch commands & checklist
# Does NOT modify existing databases, keys, or background workers.
# ==============================================================================

set -u

ZIP_PATH="/sdcard/Download/UPLOAD_TO_HOST_coops_free_phone.zip"
SITE_DIR="$HOME/coop/github_pages_site"
OUT_GUIDE="$HOME/coop/COOPS_FREE_PHONE_LAUNCH_CHECKLIST.txt"

echo "================================================================================"
echo "COOP'S FREE PHONE & HD VIDEO CALL (v5) — TERMUX LAUNCH HELPER"
echo "================================================================================"
echo ""
echo "[1] Checking local hosting assets..."
if [ -f "$ZIP_PATH" ]; then
    echo "  [OK] Zip archive found: $ZIP_PATH ($(wc -c < "$ZIP_PATH") bytes)"
    unzip -l "$ZIP_PATH" 2>/dev/null || python3 -m zipfile -l "$ZIP_PATH" 2>/dev/null
else
    echo "  [!] Zip archive not found at: $ZIP_PATH"
fi

echo ""
if [ -d "$SITE_DIR" ]; then
    echo "  [OK] Site directory found: $SITE_DIR"
    ls -lh "$SITE_DIR"
else
    echo "  [!] Site directory not found at: $SITE_DIR"
fi

cat << 'EOF' > "$OUT_GUIDE"
================================================================================
READY-TO-EXECUTE LAUNCH PLAYBOOK: Coop's Free Phone & HD Video Call (v5)
================================================================================

1. PUT IT LIVE 24/7 (PERMANENT HTTPS LINK)
   Upload-ready zip: /sdcard/Download/UPLOAD_TO_HOST_coops_free_phone.zip
   Local site files: ~/coop/github_pages_site
   Contents: index.html (v5), privacy.html, manifest.json, sw.js, icon-192.png, icon-512.png

   - Netlify Drop (Fastest 10 Seconds):
     Open https://app.netlify.com/drop -> tap Browse -> select UPLOAD_TO_HOST_coops_free_phone.zip
     Result: Permanent https://...netlify.app URL

   - Cloudflare Pages:
     Open https://pages.cloudflare.com/ -> Create project -> Upload assets -> upload UPLOAD_TO_HOST_coops_free_phone.zip
     Result: Permanent https://...pages.dev URL

   - GitHub Pages:
     Create public repo: coops-free-phone
     Upload the 6 files inside ~/coop/github_pages_site
     Enable Settings -> Pages -> Branch: main

2. CONFIGURE PAYOUTS IN COOP OWNER DESK (PIN: 7171)
   Open your permanent https://... URL -> tap "4. Coop Owner Desk" -> unlock with PIN 7171:
   - Free Phone Partner Affiliate URL: Credits partner commission on $0.00 core sign-ups
   - Video Call Sponsor / Offer URL: Opens sponsor/partner offer when launching HD Video Call rooms
   - Cash App $Cashtag & PayPal.Me: Direct checkout buttons for optional upgrades:
     * +$15 Express Activation
     * +$25/mo Hotspot
     * +$20/mo 2nd Line
     * +$10/mo Pro Video

3. PUBLISH TO X & TIKTOK (Replace https://YOUR-PERMANENT-URL with your live link)
   - X (Twitter) Post Copy:
     Coop's Free Phone & HD Video Call is live real $0.00/mo core wireless line + instant HD video rooms with zero forced fees. Only pay if you pick optional extras: https://YOUR-PERMANENT-URL

   - TikTok Profile Bio / Video Caption Copy:
     Coop's Free Phone & HD Video Call ($0/mo core plan + optional extras): https://YOUR-PERMANENT-URL

4. PACKAGE & SUBMIT TO GOOGLE PLAY CONSOLE (.AAB)
   - App Title: Coop's Free Phone & HD Video
   - Short Description: Real $0/mo free phone & line plus crystal-clear HD video calls. No forced fees.
   - Category & Pricing: App Communication Free (Contains optional paid add-ons)
   - Privacy Policy URL: https://YOUR-PERMANENT-URL/privacy.html
   - .AAB Bundle Generator: Paste permanent https:// URL into https://www.pwabuilder.com/ -> Package for Stores -> Android -> upload signed .aab to Google Play Console.
EOF

echo ""
echo "[2] Saved full launch checklist inside Termux at:"
echo "    $OUT_GUIDE"
echo ""
echo "[3] Optional: Launch Android browser directly to Netlify Drop from Termux:"
echo "    termux-open-url https://app.netlify.com/drop"
echo "================================================================================"
