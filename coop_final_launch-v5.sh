#!/data/data/com.termux/files/usr/bin/bash
# ==============================================================================
# Coop's Free Phone & HD Video Call — Final Launch & Verification Script (v5)
# Saves the final launch checklist with https://stalwart-narwhal-ed5417.netlify.app,
# prints all ready-to-paste X, TikTok, and Google Play Console (.aab) values,
# and opens your live site + PWABuilder in Chrome.
# ==============================================================================

set -u

mkdir -p "$HOME/coop"
LIVE_URL="https://stalwart-narwhal-ed5417.netlify.app"
PRIVACY_URL="https://stalwart-narwhal-ed5417.netlify.app/privacy.html"
OUT_FILE="$HOME/coop/COOPS_FREE_PHONE_FINAL_CHECKLIST.txt"

cat << 'EOF' > "$OUT_FILE"
================================================================================
COOP'S FREE PHONE & HD VIDEO CALL — FINAL LAUNCH & VERIFICATION CHECKLIST
================================================================================

1. LIVE URL & PUBLIC ACCESS
   - Live Site URL:      https://stalwart-narwhal-ed5417.netlify.app
   - Privacy Policy URL: https://stalwart-narwhal-ed5417.netlify.app/privacy.html
   - On your open Netlify screen (stalwart-narwhal-ed5417), tap "View deploy"
     to open https://stalwart-narwhal-ed5417.netlify.app and verify public access.

2. COOP OWNER DESK (PIN: 7171)
   - Scroll to "4. Coop Owner Desk" -> enter PIN 7171 -> unlock and save:
     * Free Phone Partner Affiliate URL ($0.00/mo core wireless sign-ups)
     * Video Call Sponsor / Offer URL (opened on HD Video Call launch)
     * Cash App $Cashtag & PayPal.Me (+$15 Express Activation, +$25/mo Hotspot,
       +$20/mo 2nd Line, +$10/mo Pro Video)

3. PUBLISH TO X & TIKTOK (READY TO COPY & PASTE)
   - X (Twitter):
     Coop's Free Phone & HD Video Call is live real $0.00/mo core wireless line + instant HD video rooms with zero forced fees. Only pay if you pick optional extras: https://stalwart-narwhal-ed5417.netlify.app

   - TikTok Bio / Caption:
     Coop's Free Phone & HD Video Call ($0/mo core plan + optional extras): https://stalwart-narwhal-ed5417.netlify.app

4. GOOGLE PLAY CONSOLE (.AAB) VIA PWABUILDER
   - Open https://www.pwabuilder.com/ and paste: https://stalwart-narwhal-ed5417.netlify.app
   - Choose: Package for Stores -> Android -> download signed .aab bundle
   - Google Play Console Listing Values:
     * App Title:         Coop's Free Phone & HD Video
     * Short Description: Real $0/mo free phone & line plus crystal-clear HD video calls. No forced fees.
     * Category/Pricing:  App Communication Free (Contains optional paid add-ons)
     * Privacy Policy:    https://stalwart-narwhal-ed5417.netlify.app/privacy.html
EOF

echo "================================================================================"
echo "COOP'S FREE PHONE & HD VIDEO CALL — READY FOR FINAL LAUNCH"
echo "================================================================================"
echo "[OK] Saved final checklist to: $OUT_FILE"
echo "[OK] Live URL:                 $LIVE_URL"
echo "[OK] Privacy Policy URL:       $PRIVACY_URL"
echo "================================================================================"

if command -v termux-open-url >/dev/null 2>&1; then
  echo "[OK] Opening $LIVE_URL in Chrome..."
  termux-open-url "$LIVE_URL"
fi
