import shutil
import subprocess
from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
out_html = Path.home() / "coop" / "out" / "index.html"

qa_files = sorted(outbox.glob("*qa_report*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
csv_files = sorted(outbox.glob("*_cleaned_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)

if qa_files:
    print("=== LATEST QA REPORT ===")
    print(qa_files[0].read_text(encoding="utf-8", errors="replace"))

if csv_files:
    print("=== LATEST CLEANED CSV ===")
    print(csv_files[0].read_text(encoding="utf-8", errors="replace"))

invite_uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
print("INVITE_URL:", invite_uri)

for opener in ["termux-open-url", "termux-open", "xdg-open"]:
    if shutil.which(opener):
        rc = subprocess.call([opener, invite_uri])
        print(f"Opened via {opener} (exit={rc})")
        break
else:
    print("No opener binary found; paste this URL in your browser:", invite_uri)
