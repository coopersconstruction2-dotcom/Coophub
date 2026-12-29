import datetime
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
