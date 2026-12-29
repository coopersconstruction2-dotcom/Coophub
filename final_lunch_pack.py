import shutil
import subprocess
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_html = base / "out" / "index.html"
offer_file = outbox / "offer-001_offer.txt"
comm_file = outbox / "coop_commercials.txt"

if offer_file.exists():
    txt = offer_file.read_text(encoding="utf-8", errors="replace")
    print("=== OFFER-001 READY ===")
    print(txt.strip())

if comm_file.exists():
    print("\n=== COMMERCIALS PACK READY ===")
    print(comm_file.read_text(encoding="utf-8", errors="replace"))

if out_html.exists():
    uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
    print("\nLAUNCH_URI:", uri)
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, uri])
            print(f"Opened via {opener} (exit={rc})")
            break
