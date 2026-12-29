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
    if "100% to Cash App / PayPal / eCheck" not in txt:
        txt += "\nDirect Settlement: 100% to Cash App / PayPal / eCheck (0% middleman cut; cleared verified funds only).\n"
        offer_file.write_text(txt, encoding="utf-8")
    print("=== OFFER-001 PREVIEW ===")
    print(txt.strip())

print("\n=== SAVED COMMERCIALS FILE ===")
print(comm_file, "EXISTS:", comm_file.exists())

rooms = [
    "word-stage",
    "domain-explorer",
    "cash-showdown",
    "quick-match",
]
if out_html.exists():
    for r in rooms:
        print(f"ROOM [{r}]: {out_html.as_uri()}?room={r}#coop-game-split")

    target_uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, target_uri])
            print(f"LAUNCHED [{opener}] -> exit={rc}")
            break
