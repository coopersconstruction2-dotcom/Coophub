from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "hourly_worldwide_coop.txt"

app_link = "PASTE_YOUR_PUBLIC_APP_LINK_HERE"

content = f"""COOP AROUND THE WORLD — EVERY HOUR ON THE HOUR
==============================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.
App Link: {app_link}

TOP REASONS TO DOWNLOAD THE COOP APP
-----------------------------------
1. Runs on your schedule: Built to pick up opportunities and work independently without babysitting every step.
2. Instant room access: Jump straight into live Coop rooms (word-stage, domain-explorer, cash-showdown, quick-match).
3. Practical $50.00 work package (OFFER-001): Clean data, working Python scripts, and one round of sample adjustments.
4. 100% direct settlement: Payments go straight to Cash App, PayPal, or eCheck with zero middleman cut.
5. Clear, honest payout tracking: Only cleared, verified funds count as settled earnings.

HOURLY ON-THE-HOUR SPOTS (15s EACH)
-----------------------------------
[TOP OF THE HOUR — GLOBAL DROP]
  Line: "Top of the hour—Coop is live around the world right now. Download the app, grab a room or OFFER-001, and get paid 100% direct."

[DATA & PYTHON SCRIPT HOUR]
  Line: "Every hour on the hour: messy spreadsheets cleaned and working Python scripts delivered for $50.00 under OFFER-001. Download Coop and start."

[LIVE ROOMS & ARENA HOUR]
  Line: "Every hour on the hour: step into live Coop rooms with zero middleman cut—100% direct via Cash App, PayPal, or eCheck. Download the app now."

[APP LINK & DOWNLOAD CTA]
  Line: "Download Coop here: {app_link} — cleared funds only, 100% direct settlement."
"""

out_file.write_text(content, encoding="utf-8")
print("SAVED_HOURLY_WORLDWIDE:", out_file)
print("\n" + content)
