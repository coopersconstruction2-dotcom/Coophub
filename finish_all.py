import shutil
import subprocess
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
out_html = base / "out" / "index.html"
offer_file = outbox / "offer-001_offer.txt"
comm_file = outbox / "coop_commercials.txt"

if offer_file.exists():
    txt = offer_file.read_text(encoding="utf-8", errors="replace")
    updated = txt.replace(
        "Direct Cash App / PayPal / eCheck (100% to Coop Owner, 0% middleman cut)",
        "Direct Settlement (100% to Cash App / PayPal / eCheck; 0% middleman cut; cleared verified funds only)"
    )
    offer_file.write_text(updated, encoding="utf-8")
    print("FINALIZED_OFFER:", offer_file)

if comm_file.exists():
    print("\n=== COMMERCIALS PACK ===")
    print(comm_file.read_text(encoding="utf-8", errors="replace"))

if out_html.exists():
    uri = f"{out_html.as_uri()}?room=cash-showdown#coop-game-split"
    print("ROOM_URL:", uri)
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, uri])
            print(f"Opened via {opener} (exit={rc})")
            break
