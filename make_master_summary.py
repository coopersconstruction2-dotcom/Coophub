from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "master_launch_summary.txt"
hourly_file = outbox / "hourly_worldwide_coop.txt"

app_link = "https://your-live-public-app-url-here"
if hourly_file.exists():
    for line in hourly_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("App Link:"):
            app_link = line.split("App Link:", 1)[1].strip()
            break

summary = f"""COOP MASTER LAUNCH & ENDORSEMENT SUMMARY
========================================
App Link: {app_link}
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

CORE OFFER (OFFER-001 — $50.00)
-------------------------------
- Clean and normalize messy CSV/JSON/text data + deliver a working Python script + one round of sample adjustments.
- Direct payment via Cash App, PayPal, or eCheck (0% middleman cut; cleared, verified funds only).

ENDORSEMENT & PARTICIPATION INVITE
----------------------------------
"We're live with Coop—built to pick up opportunities independently, run live Coop rooms (word-stage, domain-explorer, cash-showdown, quick-match), and deliver $50.00 data cleanup + Python script work under OFFER-001 with 100% direct pay. Check it out here: {app_link} — we look forward to your participation."

NEXT ACTION ITEMS
-----------------
1. Put your real Cash App $cashtag, PayPal handle, and live public URL into ~/coop/apply_live_details.py and run it.
2. Share this summary with prospective endorsers and clients looking for OFFER-001.
3. Track only cleared, verified funds as settled payouts.
"""

out_file.write_text(summary, encoding="utf-8")
print("SAVED_MASTER_SUMMARY:", out_file)
print("\n" + summary)
