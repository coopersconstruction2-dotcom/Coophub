from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
target = outbox / "coop_commercials.txt"

content = """COOP LAUNCH COMMERCIAL SCRIPTS (15s - 30s)
=============================================
Settlement Rule: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as real payouts.

---------------------------------------------
SPOT A: COOP ARENAS & DIRECT ROOM INVITES (20s)
---------------------------------------------
[0:00 - 0:05] HOOK (Visual: Arena switcher + room cards)
  Voiceover / On-screen: "Free play on the Word Stage or jump straight into Cash Game Rooms—no messy maze."
[0:05 - 0:12] DEMO (Visual: Clicking Word Stage or Cash Showdown + copying invite link)
  Voiceover / On-screen: "Pick your room, grab a direct invite link (?room=word-stage or ?room=cash-showdown), and step right in."
[0:12 - 0:20] CTA (Visual: Direct settlement badge + invite link)
  Voiceover / On-screen: "Coop Arenas—100% direct settlement via Cash App, PayPal, or eCheck. Grab your room link and launch."

---------------------------------------------
SPOT B: $50.00 OFFER & CLEAN WORKFLOW (20s)
---------------------------------------------
[0:00 - 0:06] HOOK (Visual: Messy CSV/list -> clean structured output)
  Voiceover / On-screen: "Stuck with messy lists or slow manual cleanup? Get a clean script and working output fast."
[0:06 - 0:14] OFFER (Visual: OFFER-001 brief — $50.00)
  Voiceover / On-screen: "Clean data, a working Python script with simple run steps, and one round of sample adjustments—all for $50.00."
[0:14 - 0:20] CTA (Visual: Cash App / PayPal / eCheck direct payment note)
  Voiceover / On-screen: "Direct payment via Cash App, PayPal, or eCheck—100% direct, zero middleman cut. Reference OFFER-001 to get started."
"""

target.write_text(content, encoding="utf-8")
print("COMMERCIALS_SAVED:", target)
