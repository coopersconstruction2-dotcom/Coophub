from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "best_money_hook.txt"

hook = """COOP — ATTENTION + PAID WORK HOOK
===================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.

[0:00 - 0:04] PATTERN INTERRUPT (PROOF FIRST)
  Line: "Stop fighting messy spreadsheets and manual busywork—watch this clean up in seconds."

[0:04 - 0:12] THE CLEAR OFFER ($50.00)
  Line: "I turn messy data into clean output and working Python scripts for $50.00 under OFFER-001—plus live Coop rooms if you want to jump in."

[0:12 - 0:20] DIRECT ACTION
  Line: "100% direct to Cash App, PayPal, or eCheck—zero middleman cut, cleared funds only. Reply OFFER-001 or grab the link and let's get to work."
"""

out_file.write_text(hook, encoding="utf-8")
print("SAVED_BEST_HOOK:", out_file)
print("\n" + hook)
