import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
outbox.mkdir(parents=True, exist_ok=True)
out_html = base / "out" / "index.html"

qa_files = sorted(outbox.glob("*qa_report*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
csv_files = sorted(outbox.glob("*_cleaned_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)

if qa_files:
    print("=== LATEST QA REPORT ===")
    print(qa_files[0].read_text(encoding="utf-8", errors="replace"))

if csv_files:
    print("=== LATEST CLEANED CSV ===")
    print(csv_files[0].read_text(encoding="utf-8", errors="replace"))

playbook = {
    "created_at": datetime.now(timezone.utc).isoformat(),
    "direct_settlement": "100% to Cash App / PayPal / eCheck (0% middleman cut)",
    "payout_rule": "Only cleared, verified funds count as settled earnings",
    "invite_links": {
        "word-stage": "?room=word-stage#coop-game-split",
        "domain-explorer": "?room=domain-explorer#coop-game-split",
        "cash-showdown": "?room=cash-showdown#coop-game-split",
        "quick-match": "?room=quick-match#coop-game-split",
    },
    "daily_launch_loop": [
        "1. Pick 1 room invite link (?room=...) and share with a clear hook.",
        "2. Run clean_client_list.py, lead_to_offer.py, and offer_builder.py on fresh leads.",
        "3. Swap YOUR_DIRECT_PAYMENT_DETAIL in offer-001_offer.txt with your real Cash App / PayPal / eCheck info.",
        "4. Follow up on unpaid/awaiting_payment requests and log only verified cleared funds.",
    ],
}
playbook_path = outbox / "coop_launch_playbook.json"
playbook_path.write_text(json.dumps(playbook, indent=2), encoding="utf-8")
print("SAVED_PLAYBOOK:", playbook_path)

if out_html.exists():
    uri = f"{out_html.as_uri()}?room=word-stage#coop-game-split"
    print("INVITE_URL:", uri)
    for opener in ["termux-open-url", "termux-open", "xdg-open"]:
        if shutil.which(opener):
            rc = subprocess.call([opener, uri])
            print(f"Opened via {opener} (exit={rc})")
            break
