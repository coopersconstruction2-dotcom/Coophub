from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_file = outbox / "coop_commercials.txt"

pack = """COOP LUNCHTIME COMMERCIAL PACK
==============================
Settlement Rule: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Payout Rule: Only cleared, verified funds count as settled earnings.

--------------------------------------------------
1. WORD & ANIMATION STAGE SPOT (15s)
Link: ?room=word-stage#coop-game-split
--------------------------------------------------
[0:00-0:04] Hook: "Test words, voice prompts, and stage ideas without friction."
[0:04-0:10] Demo: Show Word & Animation Stage card + one-tap invite copy.
[0:10-0:15] CTA: "Jump straight into Word Stage with ?room=word-stage#coop-game-split."

--------------------------------------------------
2. DOMAIN & SPEC EXPLORER SPOT (15s)
Link: ?room=domain-explorer#coop-game-split
--------------------------------------------------
[0:00-0:04] Hook: "Browse specs and project briefs in one tap instead of hunting tabs."
[0:04-0:10] Demo: Show Domain & Spec Explorer room selection & active banner.
[0:10-0:15] CTA: "Open Domain & Spec Explorer direct—100% direct settlement via Cash App, PayPal, or eCheck."

--------------------------------------------------
3. CASH SHOWDOWN & QUICK-MATCH ARENA SPOT (20s)
Links: ?room=cash-showdown#coop-game-split | ?room=quick-match#coop-game-split
--------------------------------------------------
[0:00-0:05] Hook: "Structured cash rooms with clear terms and direct settlement rails."
[0:05-0:13] Demo: Switch to Cash Game Arena, highlight Cash Showdown & Quick-Match Table.
[0:13-0:20] CTA: "100% direct to Cash App, PayPal, or eCheck—zero middleman cut; cleared funds only."

--------------------------------------------------
4. $50.00 DATA & SCRIPT OFFER SPOT (20s)
Ref: OFFER-001
--------------------------------------------------
[0:00-0:05] Hook: "Got messy spreadsheets or lead lists slowing down your day?"
[0:05-0:13] Offer: "Clean structured output, a working Python script with easy run steps, and one sample adjustment for $50.00."
[0:13-0:20] CTA: "Pay direct via Cash App, PayPal, or eCheck—100% direct, zero middleman cut. Reference OFFER-001."

--------------------------------------------------
LUNCH RECORDING CHECKLIST
--------------------------------------------------
- Frame the screen or visual clearly in the first 3 seconds.
- Speak at a steady, natural pace—aim for 35–50 words per 15–20 second take.
- Do 2–3 quick takes per spot and pick the cleanest read.
"""

out_file.write_text(pack, encoding="utf-8")
print("LUNCH_COMMERCIALS_READY:", out_file)
