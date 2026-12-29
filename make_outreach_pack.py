from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "launch_outreach_pack.txt"
hourly_file = outbox / "hourly_worldwide_coop.txt"

app_link = "PASTE_YOUR_PUBLIC_APP_LINK_HERE"
if hourly_file.exists():
    for line in hourly_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("App Link:"):
            app_link = line.split("App Link:", 1)[1].strip()
            break

pack = f"""COOP LAUNCH & CLIENT OUTREACH PACK
===================================
App Link: {app_link}
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

1. SHORT MESSAGE / POST PITCH (COPY & SEND)
-----------------------------------------
Got messy spreadsheets, lists, or repetitive data tasks? I clean and normalize messy CSV/JSON/text data and deliver a working Python script + one round of sample adjustments for $50.00 (OFFER-001).
- 100% direct payment via Cash App, PayPal, or eCheck (0% middleman cut; cleared, verified funds only)
- Coop app link: {app_link}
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

3. BEFORE YOU SEND CHECKLIST
----------------------------
- Replace any placeholder Cash App / PayPal details in ~/coop/outbox/offer-001_offer.txt with your real handles.
- Swap {app_link} for your live public URL once hosted beyond localhost.
- Keep awaiting_payment items separate until funds actually clear and verify.
"""

out_file.write_text(pack, encoding="utf-8")
print("SAVED_OUTREACH_PACK:", out_file)
print("\n" + pack)
