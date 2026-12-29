from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "launch_commercial.txt"

script = """COOP OFFICIAL LAUNCH COMMERCIAL (20s)
====================================
Direct Settlement: 100% to Cash App / PayPal / eCheck (0% middleman cut).
Payout Rule: Only cleared, verified funds count as settled earnings.

[0:00 - 0:05] OPEN & LAUNCH ANNOUNCEMENT
  Line: "We're officially open for business and launching right now—no waiting around."

[0:05 - 0:13] WHAT YOU GET
  Line: "Clean data and working Python scripts starting at $50.00 under OFFER-001, plus live Coop rooms ready to jump into."

[0:13 - 0:20] DIRECT PAYMENT & ACTION
  Line: "100% direct payment via Cash App, PayPal, or eCheck—zero middleman cut. Hit us up with OFFER-001 or grab your room link and let's get to work."
"""

out_file.write_text(script, encoding="utf-8")
print("SAVED_LAUNCH_COMMERCIAL:", out_file)
print("\n" + script)
