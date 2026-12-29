from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "cash_first_launch_commercial.txt"

script = """CASH FIRST — OPEN FOR BUSINESS & LAUNCH COMMERCIAL (20s)
==========================================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

[0:00 - 0:05] CASH FIRST & LAUNCH ANNOUNCEMENT
  Line: "Cash first—we're officially open for business and launching right now."

[0:05 - 0:13] THE $50.00 OFFER & ROOMS
  Line: "Get clean data and a working Python script for $50.00 under OFFER-001, or jump straight into live Coop rooms."

[0:13 - 0:20] 100% DIRECT PAYMENT
  Line: "100% direct to Cash App, PayPal, or eCheck—zero middleman cut, cleared funds only. Hit us up with OFFER-001 and let's get paid."
"""

out_file.write_text(script, encoding="utf-8")
print("SAVED_CASH_FIRST_SPOT:", out_file)
print("\n" + script)
