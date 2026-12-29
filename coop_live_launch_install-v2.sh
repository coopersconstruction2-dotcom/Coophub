#!/data/data/com.termux/files/usr/bin/bash
# ==============================================================================
# Coop's Free Phone & HD Video Call — Live Site & Playbook Installer (v2)
# Saves your live Netlify URL (https://stalwart-narwhal-ed5417.netlify.app)
# and complete launch checklist into ~/coop without touching any DBs/keys.
# ==============================================================================

set -u

mkdir -p "$HOME/coop"
LIVE_URL="https://stalwart-narwhal-ed5417.netlify.app"
OUT_FILE="$HOME/coop/COOPS_FREE_PHONE_LIVE_LAUNCH.txt"

cat << 'EOF' > "$OUT_FILE"
================================================================================
COOP'S FREE PHONE & HD VIDEO CALL — LIVE DEPLOYMENT & LAUNCH CONFIG
================================================================================

LIVE URL: https://stalwart-narwhal-ed5417.netlify.app
PRIVACY POLICY URL: https://stalwart-narwhal-ed5417.netlify.app/privacy.html
OWNER DESK PIN: 7171

1. NETLIFY VISIBILITY
   - In Netlify project stalwart-narwhal-ed5417, tap "Make public" so visitors can open the link without logging in.

2. COOP OWNER DESK (PIN: 7171)
   - Open https://stalwart-narwhal-ed5417.netlify.app -> scroll to "4. Coop Owner Desk" -> unlock with PIN 7171:
     * Free Phone Partner Affiliate URL
     * Video Call Sponsor / Offer URL
     * Cash App $Cashtag & PayPal.Me (+$15 Express Activation, +$25/mo Hotspot, +$20/mo 2nd Line, +$10/mo Pro Video)

3. X & TIKTOK LAUNCH POSTS
   - X (Twitter):
     Coop's Free Phone & HD Video Call is live real $0.00/mo core wireless line + instant HD video rooms with zero forced fees. Only pay if you pick optional extras: https://stalwart-narwhal-ed5417.netlify.app

   - TikTok Bio / Caption:
     Coop's Free Phone & HD Video Call ($0/mo core plan + optional extras): https://stalwart-narwhal-ed5417.netlify.app

4. GOOGLE PLAY CONSOLE (.AAB) VIA PWABUILDER
   - URL for PWABuilder (https://www.pwabuilder.com/): https://stalwart-narwhal-ed5417.netlify.app
   - App Title: Coop's Free Phone & HD Video
   - Short Description: Real $0/mo free phone & line plus crystal-clear HD video calls. No forced fees.
   - Category & Pricing: App Communication Free (Contains optional paid add-ons)
   - Privacy Policy URL: https://stalwart-narwhal-ed5417.netlify.app/privacy.html
EOF

echo "[OK] Installed live launch config to: $OUT_FILE"
echo "[OK] Live site URL recorded: $LIVE_URL"
echo ""
echo "To open your live site in Android Chrome from Termux, run:"
echo "  termux-open-url $LIVE_URL"
