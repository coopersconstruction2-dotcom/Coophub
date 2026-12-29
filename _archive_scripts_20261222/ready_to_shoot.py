import shutil
import subprocess
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_html = base / "out" / "index.html"
launch_file = outbox / "launch_commercial.txt"
offer_file = outbox / "offer-001_offer.txt"

if launch_file.exists():
    print("=== READ & RECORD: LAUNCH COMMERCIAL ===")
    print(launch_file.read_text(encoding="utf-8", errors="replace").strip())

if offer_file.exists():
    print("\n=== OFFER-001 PAYMENT SECTION ===")
    txt = offer_file.read_text(encoding="utf-8", errors="replace")
    if "How to Pay:" in txt:
        print("How to Pay:" + txt.split("How to Pay:", 1)[1].strip())

if out_html.exists():
    uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
    print("\nROOM_URL:", uri)
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, uri])
            print(f"Opened via {opener} (exit={rc})")
            break
