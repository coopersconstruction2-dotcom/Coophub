# Coop Free Phone & Front Office — Web & Google Play Launch Guide

## Step 1: Host Your Web Office for Free (HTTPS)
Upload all 4 web files from this bundle (`index.html`, `privacy.html`, `manifest.json`, `sw.js`) to any free static host:
- **GitHub Pages:** Create a public repository, upload the 4 files, and enable Pages under *Settings → Pages*.
- **Cloudflare Pages / Netlify Drop:** Drag and drop the unzipped folder to receive an instant `https://...` URL.

## Step 2: Configure Your Monetization Links (Inside the App)
1. Open your live `https://...` link and tap **3. Owner Desk** (default PIN: `7171`).
2. Paste your **Free-Phone Partner / Affiliate Redirect URL** (so every free sign-up routes through your tracking link) and enter your payout-per-signup rate.
3. Add your **Cash App `$cashtag`** and **PayPal.Me** link so members who pick optional paid upgrades get 1-tap checkout buttons.
4. *(Optional)* Paste a webhook URL (such as a free Formspree endpoint or your own API route) so every sign-up is also saved centrally.

## Step 3: Package for Google Play (Trusted Web Activity / `.aab`)
1. Go to [PWABuilder](https://www.pwabuilder.com/) or run Google's open-source [Bubblewrap CLI](https://github.com/GoogleChromeLabs/bubblewrap) (`bubblewrap init --manifest https://your-live-domain/manifest.json`).
2. Generate your signed **Android App Bundle (`.aab`)** and copy the generated `assetlinks.json` into `/.well-known/assetlinks.json` on your host so the app opens full-screen without a browser bar.
3. In [Google Play Console](https://play.google.com/console/):
   - Create a new **Free** app listing.
   - Paste your hosted `privacy.html` URL into the **Privacy Policy** field.
   - Upload your `.aab` bundle to Production (or Internal/Closed Testing first) and submit for review.
