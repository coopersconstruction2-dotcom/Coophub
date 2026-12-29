from pathlib import Path

# --- EDIT THESE THREE VALUES BEFORE RUNNING ---
CASHTAG = "$YOUR_REAL_CASHTAG"
PAYPAL = "your-real-paypal@example.com"
PUBLIC_APP_LINK = "https://your-live-public-app-url-here"
# ---------------------------------------------

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)

offer_file = outbox / "offer-001_offer.txt"
hourly_file = outbox / "hourly_worldwide_coop.txt"
outreach_file = outbox / "launch_outreach_pack.txt"

clean_pay = (
    "How to Pay:\n"
    "Direct Settlement (100% to Coop Owner — 0% middleman cut):\n"
    f"  - Cash App: {CASHTAG}\n"
    f"  - PayPal: {PAYPAL}\n"
    "  - eCheck: eCheck details provided upon invoice approval\n"
    "Amount Due: $50.00\n"
    "Reference / Invoice ID: OFFER-001\n"
    "Note: Please include 'OFFER-001' in the payment note.\n"
    "Settlement Rule: Only cleared, verified funds count as settled payouts.\n"
)

if offer_file.exists():
    raw = offer_file.read_text(encoding="utf-8", errors="replace")
    head = raw.split("How to Pay:", 1)[0].rstrip()
    offer_file.write_text(head + "\n\n" + clean_pay, encoding="utf-8")
    print("UPDATED_OFFER:", offer_file)

hourly_content = f"""COOP AROUND THE WORLD — EVERY HOUR ON THE HOUR
==============================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.
App Link: {PUBLIC_APP_LINK}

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
  Line: "Download Coop here: {PUBLIC_APP_LINK} — cleared funds only, 100% direct settlement."
"""
hourly_file.write_text(hourly_content, encoding="utf-8")
print("UPDATED_HOURLY:", hourly_file)

outreach_content = f"""COOP LAUNCH & CLIENT OUTREACH PACK
===================================
App Link: {PUBLIC_APP_LINK}
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

1. SHORT MESSAGE / POST PITCH (COPY & SEND)
-----------------------------------------
Got messy spreadsheets, lists, or repetitive data tasks? I clean and normalize messy CSV/JSON/text data and deliver a working Python script + one round of sample adjustments for $50.00 (OFFER-001).
- 100% direct payment via Cash App ({CASHTAG}), PayPal ({PAYPAL}), or eCheck (0% middleman cut; cleared, verified funds only)
- Coop app link: {PUBLIC_APP_LINK}
Reply OFFER-001 with a small sample to get started.

2. SAMPLE BEFORE -> AFTER PROOF
-------------------------------
Before:
  "  alice smith , ALICE@EXAMPLE.COM , $50.00  "
  "bob jones, bob.jones@example.com , 50"
  "  alice smith , ALICE@EXAMPLE.COM , $50.00  " (duplicate)

After:
  Alice Smith | alice@example.com | $50.00
  Bob Jones | bob.jones@example.com | $50.00
"""
outreach_file.write_text(outreach_content, encoding="utf-8")
print("UPDATED_OUTREACH:", outreach_file)
