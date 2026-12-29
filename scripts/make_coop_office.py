import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/data/data/com.termux/files/home/coop")
DB_PATH = BASE / "coop.sqlite3"
OFFICE_DIR = BASE / "office"
OFFICE_DL = Path("/sdcard/Download/coop_office_pack.html")
OFFICE_DIR.mkdir(parents=True, exist_ok=True)

now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(DB_PATH)
conn.execute("""
CREATE TABLE IF NOT EXISTS office_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_type TEXT NOT NULL,
    title TEXT NOT NULL,
    counterparty TEXT NOT NULL DEFAULT 'General / Open',
    rail TEXT NOT NULL DEFAULT 'cash_app',
    status TEXT NOT NULL DEFAULT 'draft_ready',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
)
""")
if conn.execute("SELECT COUNT(*) FROM office_records").fetchone()[0] == 0:
    seeds = [
        ("partner_agreement", "Vendor & Plug-In Door Terms", "Plug-In Vendors & Spots", "cash_app", "draft_ready", "Settles only after verified receipt on Cash App, PayPal, or eCheck."),
        ("earning_rules", "Verified Contribution & Reward Rules", "Contributors & Creators", "cash_app", "active_draft", "No unverified or simulated payouts marked as settled."),
        ("operations_log", "Coop Daily Office & GPS Desk Checklist", "Steven Cooper / Coop Ops", "cash_app", "live_ready", "Verify GPS spots, active happenings, vendor offers, and paperwork before launch."),
    ]
    conn.executemany(
        "INSERT INTO office_records (doc_type, title, counterparty, rail, status, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(*s, now) for s in seeds],
    )
conn.commit()
conn.close()

(OFFICE_DIR / "VENDOR_PARTNER_AGREEMENT_DRAFT.md").write_text(
    "# COOP VENDOR & PLUG-IN DOOR AGREEMENT (WORKING DRAFT)\n\n"
    "- Operator: Coop / Plug-In Hub\n"
    "- Accepted Rails: Cash App, PayPal, eCheck\n"
    "- Settlement Standard: Tracked as pending/unverified until funds are verified received on an approved rail.\n"
    "- Review Note: Working draft - review with a local business attorney or CPA before binding use.\n",
    encoding="utf-8",
)

(OFFICE_DIR / "EARNING_RULES_AND_COMPLIANCE.md").write_text(
    "# COOP EARNING RULES & VERIFICATION STANDARD (WORKING DRAFT)\n\n"
    "1. Real contributions and verified referrals/deliverables only.\n"
    "2. Never mark simulated or unverified payouts as cashed out or settled.\n"
    "3. Keep clear records of rail (Cash App, PayPal, eCheck), date, amount, and confirmation.\n",
    encoding="utf-8",
)

page = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>COOP - Office &amp; Paperwork</title>
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#070911;color:#f8fafc;padding:20px}
.wrap{max-width:980px;margin:0 auto;display:grid;gap:16px}
.card{background:#111728;border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:18px}
h1,h2{margin:0 0 8px}
p,li{color:#cbd5e1;line-height:1.5}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>COOP Office, Paperwork &amp; Earning Rules</h1>
    <p>Working operational drafts for vendor plug-ins, contributor rules, and verified settlement across <strong>Cash App</strong>, <strong>PayPal</strong>, and <strong>eCheck</strong>. Review with a local attorney or CPA for legal/tax compliance.</p>
  </div>
  <div class="card">
    <h2>Ways People Can Earn &amp; Plug In</h2>
    <ul>
      <li><strong>Vendor &amp; Door Plug-Ins:</strong> Bring local businesses, services, food spots, or crafts into Coop hubs with clear promos.</li>
      <li><strong>Verified Referrals &amp; Leads:</strong> Track real-world leads and deliverables with clear terms upfront.</li>
      <li><strong>Settlement Rule:</strong> Keep rewards pending/unverified until verified received via Cash App, PayPal, or eCheck; never log fake/unverified payouts as settled.</li>
    </ul>
  </div>
</div>
</body>
</html>
"""
(OFFICE_DIR / "coop_office_pack.html").write_text(page, encoding="utf-8")
try:
    OFFICE_DL.write_text(page, encoding="utf-8")
    print("Built office pack and copied to /sdcard/Download/coop_office_pack.html")
except Exception as e:
    print(f"Built office pack (Download copy note: {e})")
