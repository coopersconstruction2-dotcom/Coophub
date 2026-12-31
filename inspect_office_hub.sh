#!/data/data/com.termux/files/usr/bin/bash

cd ~/coop || exit 1
OUT="$HOME/coop/OFFICE_HUB_DEEP_INSPECTION.txt"

python - <<'PY' > "$OUT" 2>&1
from pathlib import Path

files = [
    Path("hub_app.py"),
    Path("hub_app_repaired.pre_revenue_safety.py"),
    Path("webhook_reconciler.py"),
    Path("patch_hub_app_202.py")
]

terms = (
    "@app.", "sqlite3.connect", "DATABASE",
    "def ", "offices", "revenue-summary",
    "confirm-payment", "webhook", "payout",
    "payment", "approval"
)

for path in files:
    print("\n" + "="*75)
    print("FILE:", path)
    print("EXISTS:", path.exists())

    if not path.exists():
        continue

    lines = path.read_text(errors="replace").splitlines()
    print("TOTAL LINES:", len(lines))

    print("\n--- INITIAL CONFIGURATION ---")
    for i, line in enumerate(lines[:110], 1):
        print(f"{i}: {line}")

    print("\n--- ROUTES, DATABASES AND BUSINESS LOGIC ---")
    shown = set()
    for i, line in enumerate(lines):
        if any(term in line for term in terms):
            start = max(0, i-2)
            end = min(len(lines), i+5)
            if any(n in shown for n in range(start,end)):
                continue
            print(f"\n--- LINES {start+1}-{end} ---")
            for n in range(start,end):
                print(f"{n+1}: {lines[n]}")
                shown.add(n)

print("\n===== INSPECTION COMPLETE =====")
PY

echo "Saved: $OUT"
echo "===== OFFICE HUB INSPECTION FINISHED ====="
