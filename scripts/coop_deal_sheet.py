import html as html_mod
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
OUT_HTML = Path("/data/data/com.termux/files/home/coop/out/coop_deal_sheet.html")
DL_HTML = Path("/sdcard/Download/coop_deal_sheet.html")
OUT_HTML.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
hubs = [dict(r) for r in conn.execute("SELECT * FROM food_hubs ORDER BY id").fetchall()]
vendors = []
try:
    vendors = [dict(r) for r in conn.execute("SELECT * FROM vendor_plugins ORDER BY id DESC").fetchall()]
except sqlite3.OperationalError:
    vendors = []
conn.close()

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
hub_rows = "".join(
    f"<tr><td><strong>{html_mod.escape(str(h['name']))}</strong><br><code>{html_mod.escape(str(h['slug']))}</code></td>"
    f"<td>{html_mod.escape(str(h['focus']))}</td>"
    f"<td>{html_mod.escape(str(h['platform_cut_pct']))}%</td>"
    f"<td>{html_mod.escape(str(h['accepted_rails']))}</td></tr>"
    for h in hubs
)
vendor_rows = "".join(
    f"<tr><td><strong>{html_mod.escape(str(v['business_name']))}</strong></td>"
    f"<td><code>{html_mod.escape(str(v['hub_slug']))}</code></td>"
    f"<td>{html_mod.escape(str(v['promo_offer']))}</td>"
    f"<td><strong>{html_mod.escape(str(v['preferred_rail']))}</strong></td></tr>"
    for v in vendors
) or "<tr><td colspan='4'>No vendors registered yet.</td></tr>"

doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>COOP - Vendor &amp; Partner Deal Sheet</title>
<style>
body {{ margin:0; font-family:system-ui,sans-serif; background:#070a12; color:#f8fafc; padding:20px; }}
.box {{ max-width:980px; margin:0 auto; display:grid; gap:20px; }}
.card {{ background:#111726; border:1px solid rgba(255,255,255,.12); border-radius:20px; padding:18px; }}
table {{ width:100%; border-collapse:collapse; font-size:.86rem; }}
th, td {{ text-align:left; padding:10px; border-bottom:1px solid rgba(255,255,255,.08); }}
th {{ color:#94a3b8; font-size:.76rem; text-transform:uppercase; }}
@media print {{ body {{ background:#fff; color:#000; }} .card {{ border-color:#ccc; }} }}
</style>
</head>
<body>
<div class="box">
  <div class="card">
    <h1 style="margin:0 0 6px;">COOP Vendor &amp; Plug-In Partner Sheet</h1>
    <p style="margin:0;color:#94a3b8;">Generated {html_mod.escape(now)} · Settlement tied strictly to verified receipt on Cash App, PayPal, or eCheck.</p>
  </div>
  <div class="card">
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Active Plug-In Hubs</h2>
    <table><thead><tr><th>Hub</th><th>Focus</th><th>Cut</th><th>Rails</th></tr></thead><tbody>{hub_rows}</tbody></table>
  </div>
  <div class="card">
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Registered Vendors</h2>
    <table><thead><tr><th>Business</th><th>Hub</th><th>Promo Offer</th><th>Preferred Rail</th></tr></thead><tbody>{vendor_rows}</tbody></table>
  </div>
</div>
</body>
</html>
"""
OUT_HTML.write_text(doc, encoding="utf-8")
try:
    DL_HTML.write_text(doc, encoding="utf-8")
    print(f"Wrote {OUT_HTML} and copied to {DL_HTML}")
except Exception as e:
    print(f"Wrote {OUT_HTML} (Download skipped: {e})")
