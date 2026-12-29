import os
import subprocess
import sys
from pathlib import Path

base = Path.home() / "coop"
out_dir = base / "out"
outbox = base / "outbox"
out_dir.mkdir(parents=True, exist_ok=True)
outbox.mkdir(parents=True, exist_ok=True)

index_html = out_dir / "index.html"
if not index_html.exists():
    index_html.write_text(
        """<!doctype html>
<html>
<head><meta charset="utf-8"><title>Coop Live</title></head>
<body>
  <h1>Coop Is Live</h1>
  <p>Direct settlement: 100% to Cash App / PayPal / eCheck (0% middleman cut). Cleared, verified funds only.</p>
  <p>Rooms: word-stage | domain-explorer | cash-showdown | quick-match</p>
</body>
</html>
""",
        encoding="utf-8",
    )

# Update this once you publish to a public URL (e.g. Cloudflare / GitHub / domain)
app_link = "http://127.0.0.1:8787/?room=word-stage#coop-game-split"

hourly_txt = outbox / "hourly_worldwide_coop.txt"
hourly_content = f"""COOP AROUND THE WORLD — EVERY HOUR ON THE HOUR
==============================================
Settlement: 100% direct to Cash App / PayPal / eCheck (0% middleman cut).
Ledger Rule: Only cleared, verified funds count as settled earnings.
App Link: {app_link}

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
  Line: "Download Coop here: {app_link} — cleared funds only, 100% direct settlement."
"""
hourly_txt.write_text(hourly_content, encoding="utf-8")

pulse_script = base / "hourly_pulse.py"
pulse_script.write_text(
    """import datetime
from pathlib import Path

spots = [
    "Top of the hour—Coop is live around the world right now. Download the app, grab a room or OFFER-001, and get paid 100% direct.",
    "Every hour on the hour: messy spreadsheets cleaned and working Python scripts delivered for $50.00 under OFFER-001. Download Coop and start.",
    "Every hour on the hour: step into live Coop rooms with zero middleman cut—100% direct via Cash App, PayPal, or eCheck. Download the app now.",
]

now = datetime.datetime.now()
spot = spots[now.hour % len(spots)]
hourly_file = Path.home() / "coop" / "outbox" / "hourly_worldwide_coop.txt"
link_line = ""
if hourly_file.exists():
    for line in hourly_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("App Link:"):
            link_line = line
            break

print(f"[{now.strftime('%Y-%m-%d %H:%M')}] COOP HOURLY SPOT:")
print(" ", spot)
if link_line:
    print(" ", link_line)
""",
    encoding="utf-8",
)

# Start local HTTP server on 127.0.0.1:8787 if not already listening
check = subprocess.run(["pgrep", "-f", "http.server 8787"], capture_output=True, text=True)
if check.returncode != 0:
    subprocess.Popen(
        [sys.executable, "-m", "http.server", "8787", "--bind", "127.0.0.1", "--directory", str(out_dir)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    print("SERVER_STARTED: http://127.0.0.1:8787")
else:
    print("SERVER_ALREADY
while true; do python3 ~/coop/hourly_pulse.py; sleep 3600; done
cat << 'EOF' > /data/data/com.termux/files/home/coop/make_best_hook.py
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
