#!/usr/bin/env python3
import html, sqlite3
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

DB_PATH = Path("coop_master_ops.sqlite3")
HOST, PORT = "127.0.0.1", 8788

LANES = {
    "coop_workflow": "Coop Local-First Workflow & Tracking Setup (Python/SQLite • Architectural Background)",
    "studio_slot": "Group Studio, Podcast, Show & Content Slot",
    "kitchen_slot": "Group Kitchen, Prep, Food & Show Slot",
    "trial_slot": "First-Chance Trial Slot ('Give Them a Shot')",
}

def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS intake_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_utc TEXT NOT NULL,
            contact_name TEXT NOT NULL,
            contact_handle TEXT NOT NULL,
            lane_key TEXT NOT NULL,
            group_size_or_scope TEXT NOT NULL,
            preferred_window TEXT NOT NULL,
            agreed_standard_rates INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_vetting'
        )
    """)
    conn.commit()
    conn.close()

def render_page(message: str = "") -> str:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT id, contact_name, contact_handle, lane_key, group_size_or_scope, preferred_window, status FROM intake_requests ORDER BY id DESC LIMIT 30"
    ).fetchall()
    conn.close()

    options_html = "".join(f'<option value="{html.escape(k)}">{html.escape(v)}</option>' for k, v in LANES.items())
    rows_html = "".join(
        f"<tr><td>#{r[0]}</td><td>{html.escape(r[1])} ({html.escape(r[2])})</td>"
        f"<td>{html.escape(LANES.get(r[3], r[3]))}</td><td>{html.escape(r[4])}</td>"
        f"<td>{html.escape(r[5])}</td><td><strong>{html.escape(r[6])}</strong></td></tr>"
        for r in rows
    ) or '<tr><td colspan="6" style="color:#8b949e;text-align:center;">No submissions logged yet.</td></tr>'
    banner = f'<div style="background:#1f6feb;color:#fff;padding:12px;border-radius:8px;margin-bottom:16px;">{html.escape(message)}</div>' if message else ""

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Coop &amp; Group Slots — Master Operations Console</title>
<style>
  body {{ font-family: sans-serif; background: #0d1117; color: #f0f6fc; margin: 0; padding: 24px; }}
  .wrap {{ max-width: 960px; margin: 0 auto; }}
  .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 20px; margin-bottom: 24px; }}
  label {{ display: block; font-weight: 600; margin: 12px 0 4px; }}
  input, select {{ width: 100%; padding: 10px; border-radius: 6px; border: 1px solid #30363d; background: #0d1117; color: #f0f6fc; box-sizing: border-box; }}
  button {{ margin-top: 16px; background: #238636; color: #fff; border: none; padding: 12px 20px; border-radius: 8px; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
  th, td {{ border-bottom: 1px solid #30363d; padding: 10px 8px; text-align: left; }}
</style></head><body><div class="wrap">
<h1>Coop &amp; Group Slots — Master Operations Console</h1>
<p style="color:#8b949e;">Standard Rates Only • Zero Discounts • Built-In Structure &amp; Local-First Tracking</p>
{banner}
<div class="card"><form method="POST" action="/submit">
  <label>Contact / Crew Lead Name</label><input type="text" name="contact_name" required>
  <label>Phone, Email, or Social Handle</label><input type="text" name="contact_handle" required>
  <label>Select Lane</label><select name="lane_key">{options_html}</select>
  <label>Group Size or Workflow Scope</label><input type="text" name="group_size_or_scope" required>
  <label>Preferred Day &amp; Time Window</label><input type="text" name="preferred_window" required>
  <label style="margin-top:14px;"><input type="checkbox" name="agreed_standard_rates" value="1" required style="width:auto;"> Confirm standard rates, strict start/end times, house rules, and deposit.</label>
  <button type="submit">Log &amp; Queue for Vetting</button>
</form></div>
<div class="card"><h2>Active Vetting &amp; Booking Queue</h2>
<table><thead><tr><th>ID</th><th>Lead</th><th>Lane</th><th>Size / Scope</th><th>Window</th><th>Status</th></tr></thead>
<tbody>{rows_html}</tbody></table></div></div></body></html>"""

class MasterHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(render_page().encode("utf-8"))
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = parse_qs(self.rfile.read(length).decode("utf-8"))
        name = data.get("contact_name", [""])[0].strip()
        handle = data.get("contact_handle", [""])[0].strip()
        lane = data.get("lane_key", ["coop_workflow"])[0].strip()
        scope = data.get("group_size_or_scope", [""])[0].strip()
        window = data.get("preferred_window", [""])[0].strip()
        agreed = 1 if data.get("agreed_standard_rates", ["0"])[0] == "1" else 0
        if name and handle and scope and window and agreed:
            init_db()
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO intake_requests (submitted_utc, contact_name, contact_handle, lane_key, group_size_or_scope, preferred_window, agreed_standard_rates, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now(timezone.utc).isoformat(), name, handle, lane, scope, window, agreed, "pending_vetting"),
            )
            conn.commit()
            conn.close()
            msg = f"Logged intake for {name}."
        else:
            msg = "All fields required."
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(render_page(msg).encode("utf-8"))

if __name__ == "__main__":
    init_db()
    print(f"Coop Master Operations Console live at http://{HOST}:{PORT}")
    HTTPServer((HOST, PORT), MasterHandler).serve_forever()
