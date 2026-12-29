import shutil
import subprocess
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
out_html = base / "out" / "index.html"
comm_file = outbox / "coop_commercials.txt"
offer_file = outbox / "offer-001_offer.txt"

if offer_file.exists():
    txt = offer_file.read_text(encoding="utf-8", errors="replace")
    updated = txt.replace(
        "Disabled (no Cash App) / Disabled (no PayPal)",
        "Direct Cash App / PayPal / eCheck (100% to Coop Owner, 0% middleman cut)"
    )
    offer_file.write_text(updated, encoding="utf-8")
    print("OFFER_READY:", offer_file)

if comm_file.exists():
    print("\n=== LUNCH COMMERCIAL SCRIPT (READ & RECORD) ===")
    print(comm_file.read_text(encoding="utf-8", errors="replace"))

if out_html.exists():
    uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
    print("OPENING_ROOM:", uri)
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, uri])
            print(f"Launched via {opener} (exit={rc})")
            break
