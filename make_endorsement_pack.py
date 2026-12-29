from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "endorsement_launch_pack.txt"
hourly_file = outbox / "hourly_worldwide_coop.txt"

app_link = "https://your-live-public-app-url-here"
if hourly_file.exists():
    for line in hourly_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("App Link:"):
            app_link = line.split("App Link:", 1)[1].strip()
            break

pack = f"""COOP APP — ENDORSEMENT POTENTIAL & LAUNCH INVITATION
======================================================
App Link: {app_link}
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
Check it out here: {app_link}
We'd love to have you jump in, test the rooms, and be part of what we're building—we look forward to your participation.

3. SHORT ENDORSEMENT HOOKS (10–15s)
-----------------------------------
- Room Test Hook: "Coop just launched—jump into the live rooms, see how it runs, and test OFFER-001 with 100% direct pay. Link: {app_link}"
- Builder / Automation Hook: "If you deal with messy data or want autonomous task execution with zero middleman cut, Coop is live now. Grab the link and join in: {app_link}"
"""

out_file.write_text(pack, encoding="utf-8")
print("SAVED_ENDORSEMENT_PACK:", out_file)
print("\n" + pack)
