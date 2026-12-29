from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "worldwide_app_launch.txt"

script = """COOP APP — WORLDWIDE LAUNCH COMMERCIAL (20s)
===============================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

[0:00 - 0:05] GLOBAL LAUNCH & CASH FIRST
  Line: "Cash first—the Coop app is launching worldwide right now, built to run independently."

[0:05 - 0:13] WHAT IT DOES & $50.00 OFFER
  Line: "Pick up work, jump into live Coop rooms, or grab clean data and working Python scripts starting at $50.00 under OFFER-001."

[0:13 - 0:20] APP LINK & 100% DIRECT PAY
  Line: "100% direct payment via Cash App, PayPal, or eCheck—zero middleman cut, cleared funds only. Grab the app link attached and let's work."
"""

out_file.write_text(script, encoding="utf-8")
print("SAVED_WORLDWIDE_COMMERCIAL:", out_file)
print("\n" + script)
