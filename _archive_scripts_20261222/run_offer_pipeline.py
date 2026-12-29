import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

base = Path.home() / "coop"
outbox = base / "outbox"
outbox.mkdir(parents=True, exist_ok=True)

# 1. Run existing scripts if present
for script_name in ["clean_client_list.py", "lead_to_offer.py", "offer_builder.py"]:
    sp = base / script_name
    if sp.exists():
        print(f"--- Running {script_name} ---")
        rc = subprocess.call([sys.executable, str(sp)])
        print(f"--- {script_name} exit code: {rc} ---")
    else:
        print(f"--- {script_name} not found yet; creating clean starter ---")
        if script_name == "clean_client_list.py":
            sp.write_text(
                "import csv\nfrom pathlib import Path\n"
                "src = Path.home() / 'coop' / 'outbox' / 'raw_leads.csv'\n"
                "dst = Path.home() / 'coop' / 'outbox' / 'cleaned_leads.csv'\n"
                "if not src.exists():\n"
                "    src.write_text('name,contact,project\\nSample Client,direct@example.com,Data Cleanup & Formatting\\n', encoding='utf-8')\n"
                "seen = set()\n"
                "rows = []\n"
                "with src.open(encoding='utf-8', errors='replace') as f:\n"
                "    for r in csv.DictReader(f):\n"
                "        key = (r.get('name','').strip().lower(), r.get('contact','').strip().lower())\n"
                "        if any(key) and key not in seen:\n"
                "            seen.add(key)\n"
                "            rows.append({k: (v or '').strip() for k, v in r.items()})\n"
                "with dst.open('w', newline='', encoding='utf-8') as f:\n"
                "    w = csv.DictWriter(f, fieldnames=['name', 'contact', 'project'])\n"
                "    w.writeheader()\n"
                "    w.writerows(rows)\n"
                "print('CLEANED_LEADS:', len(rows), '->', dst)\n",
                encoding="utf-8",
            )
        elif script_name == "lead_to_offer.py":
            sp.write_text(
                "import csv, json\nfrom pathlib import Path\n"
                "cleaned = Path.home() / 'coop' / 'outbox' / 'cleaned_leads.csv'\n"
                "offers_out = Path.home() / 'coop' / 'outbox' / 'offers_batch.json'\n"
                "offers = []\n"
                "if cleaned.exists():\n"
                "    with cleaned.open(encoding='utf-8', errors='replace') as f:\n"
                "        for row in csv.DictReader(f):\n"
                "            offers.append({\n"
                "                'client': row.get('name') or 'Client',\n"
                "                'contact': row.get('contact') or '',\n"
                "                'scope': row.get('project') or 'Direct Coop Deliverable',\n"
                "                'split_to_coop_owner': '100%',\n"
                "                'platform_fee': '0%',\n"
                "                'payment_rails': ['Cash App', 'PayPal', 'eCheck'],\n"
                "                'payout_rule': 'Only cleared, verified funds count as settled earnings.'\n"
                "            })\n"
                "offers_out.write_text(json.dumps(offers, indent=2), encoding='utf-8')\n"
                "print('OFFERS_GENERATED:', len(offers), '->', offers_out)\n",
                encoding="utf-8",
            )
        elif script_name == "offer_builder.py":
            sp.write_text(
                "import json\nfrom pathlib import Path\n"
                "src = Path.home() / 'coop' / 'outbox' / 'offers_batch.json'\n"
                "brief = Path.home() / 'coop' / 'outbox' / 'ready_offer_summary.txt'\n"
                "items = json.loads(src.read_text(encoding='utf-8')) if src.exists() else []\n"
                "lines = [\n"
                "    'COOP DIRECT OFFER SUMMARY',\n"
                "    'Direct Settlement: 100% to Cash App / PayPal / eCheck (Zero Middleman Cut)',\n"
                "    'Accounting Rule: Verified cleared funds only (no unverified/simulated payouts)',\n"
                "    f'Total Prepared Offers: {len(items)}',\n"
                "]\n"
                "for idx, it in enumerate(items, 1):\n"
                "    lines.append(f\"{idx}. {it.get('client')} — {it.get('scope')} | Rails: {', '.join(it.get('payment_rails', []))}\")\n"
                "brief.write_text('\\n'.join(lines) + '\\n', encoding='utf-8')\n"
                "print('OFFER_BRIEF_SAVED:', brief)\n",
                encoding="utf-8",
            )
        subprocess.call([sys.executable, str(sp)])

manifest = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "direct_settlement": "100% to Cash App / PayPal / eCheck",
    "middleman_cut": "0%",
    "verified_cleared_funds_only": True,
    "room_invites": [
        "?room=word-stage#coop-game-split",
        "?room=domain-explorer#coop-game-split",
        "?room=cash-showdown#coop-game-split",
        "?room=quick-match#coop-game-split",
    ],
}
(outbox / "coop_launch_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print("MANIFEST_WRITTEN:", outbox / "coop_launch_manifest.json")
