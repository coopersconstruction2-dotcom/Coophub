#!/usr/bin/env python3
import sqlite3, sys
from pathlib import Path

DB_PATH = Path.home() / "coop" / "coop_master_ops.sqlite3"

def list_requests():
    if not DB_PATH.exists():
        print("Database not found yet.")
        return
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT id, submitted_utc, contact_name, contact_handle, lane_key, group_size_or_scope, preferred_window, status FROM intake_requests ORDER BY id DESC"
    ).fetchall()
    conn.close()
    if not rows:
        print("0 submissions logged yet.")
        return
    for r in rows:
        print(f"#{r[0]} [{r[7]}] {r[2]} ({r[3]}) | Lane: {r[4]} | Scope: {r[5]} | Window: {r[6]} | {r[1]}")

def update_status(req_id: int, new_status: str):
    if not DB_PATH.exists():
        print("Database not found yet (0 submissions logged).")
        return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("UPDATE intake_requests SET status = ? WHERE id = ?", (new_status, req_id))
    conn.commit()
    conn.close()
    if cur.rowcount:
        print(f"Updated #{req_id} -> {new_status}")
    else:
        print(f"Request #{req_id} not found.")
        list_requests()

if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] in ("vetted", "booked", "declined"):
        update_status(int(args[1]), args[0])
    else:
        list_requests()
