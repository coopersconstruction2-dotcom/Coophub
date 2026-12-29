from pathlib import Path

CASHTAG = ""
PAYPAL = "YOUR_ACTUAL_PAYPAL"
PUBLIC_APP_LINK = "YOUR_ACTUAL_APP_URL"

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)

offer_file = outbox / "offer-001_offer.txt"
hourly_file = outbox / "hourly_worldwide_coop.txt"
outreach_file = outbox / "launch_outreach_pack.txt"
endorsement_file = outbox / "endorsement_launch_pack.txt"
summary_file = outbox / "master_launch_summary.txt"

payment_block = (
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
    existing = offer_file.read_text(encoding="utf-8", errors="replace")
    prefix = existing.split("How to Pay:", 1)[0].rstrip()
    offer_file.write_text(prefix + "\n\n" + payment_block, encoding="utf-8")
else:
    offer_file.write_text("OFFER-001 — $50.00 Data Cleanup & Python Script\n\n" + payment_block, encoding="utf-8")

hourly_file.write_text(
    f"""COOP AROUND THE WORLD — EVERY HOUR ON THE HOUR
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
""",
    encoding="utf-8",
)

outreach_file.write_text(
    f"""COOP LAUNCH & CLIENT OUTREACH PACK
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
""",
    encoding="utf-8",
)

endorsement_file.write_text(
    f"""COOP APP — ENDORSEMENT POTENTIAL & LAUNCH INVITATION
======================================================
App Link: {PUBLIC_APP_LINK}
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

1. WHY ENDORSERS & PARTNERS PAY ATTENTION
----------------------------------------
- Autonomous execution angle: Built to pick up opportunities and run independently rather than relying on constant hand-holding.
- Interactive Coop rooms: Endorsers can test-drive live rooms (word-stage, domain-explorer, cash-showdown, quick-match) right from the link.
- Concrete $50.00 entry offer (OFFER-001): Data cleanup + working Python script + one round of sample adjustments gives audiences a clear, practical use case.
- Transparent direct pay: 100% direct settlement via Cash App, PayPal, or eCheck with zero middleman cut—only cleared, verified funds count as settled.

2. LAUNCH & PARTICIPATION INVITE (COPY & SEND)
----------------------------------------------
We're live with Coop—built to pick up opportunities independently, run live Coop rooms, and deliver $50.00 data cleanup + Python script work under OFFER-001 with 100% direct pay (Cash App, PayPal, or eCheck; zero middleman cut; cleared, verified funds only).
Check it out here: {PUBLIC_APP_LINK}
We'd love to have you jump in, test the rooms, and be part of what we're building—we look forward to your participation.
""",
    encoding="utf-8",
)

summary_file.write_text(
    f"""COOP MASTER LAUNCH & ENDORSEMENT SUMMARY
========================================
App Link: {PUBLIC_APP_LINK}
Direct Pay: Cash App {CASHTAG} | PayPal {PAYPAL} | eCheck (100% direct, 0% middleman cut)
Ledger Rule: Only cleared, verified funds count as settled earnings.

CORE OFFER (OFFER-001 — $50.00)
-------------------------------
- Clean and normalize messy CSV/JSON/text data + deliver a working Python script + one round of sample adjustments.

ENDORSEMENT & PARTICIPATION INVITE
----------------------------------
"We're live with Coop—built to pick up opportunities independently, run live Coop rooms (word-stage, domain-explorer, cash-showdown, quick-match), and deliver $50.00 data cleanup + Python script work under OFFER-001 with 100% direct pay. Check it out here: {PUBLIC_APP_LINK} — we look forward to your participation."
""",
    encoding="utf-8",
)

print("SYNCED_FILES:")
for p in (offer_file, hourly_file, outreach_file, endorsement_file, summary_file):
    text = p.read_text(encoding="utf-8", errors="replace")
    has_placeholder = any(tok in text for tok in ("YOUR_REAL_CASHTAG", "your-real-paypal", "your-live-public-app-url"))
    print(f" - {p.name}: exists={p.exists()}, has_placeholder={has_placeholder}")
