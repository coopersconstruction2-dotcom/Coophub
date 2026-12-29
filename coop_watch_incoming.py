#!/usr/bin/env python3
import sqlite3, time
from pathlib import Path

DB_PATH = Path.home() / "coop" / "coop_master_ops.sqlite3"
print(f"Watching {DB_PATH} for new submissions (Ctrl+C to stop)...")
last_count = -1

while True:
    rows = []
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        rows = conn.execute(
            "SELECT id, submitted_utc, contact_name, contact_handle, lane_key, group_size_or_scope, preferred_window, status FROM intake_requests ORDER BY id DESC"
        ).fetchall()
        conn.close()
    if len(rows) != last_count:
        if not rows:
            print("[QUEUE] 0 submissions logged yet — waiting for incoming visitors...")
        else:
            print(f"\n[NEW SUBMISSION] Total in queue: {len(rows)}")
            for r in rows:
                print(f"  #{r[0]} [{r[7]}] {r[2]} ({r[3]}) | Lane: {r[4]} | Scope: {r[5]} | Window: {r[6]} | {r[1]}")
        last_count = len(rows)
    time.sleep(5)
