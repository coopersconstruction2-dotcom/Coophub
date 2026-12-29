#!/usr/bin/env python3
import sqlite3
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"

def enforce_paid_only():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")

    # Create system config table if not present
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_system_config (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Set Policy Flags
    cur.execute("INSERT OR REPLACE INTO coop_system_config (key, value) VALUES ('opportunity_qualification_mode', 'PAID_ONLY');")
    cur.execute("INSERT OR REPLACE INTO coop_system_config (key, value) VALUES ('min_paid_opportunity_threshold', '0.01');")

    # Log in coop_audit_log
    cur.execute('''
    INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
    VALUES (0, 'config_update', 'policy_enforced', 'owner_command', 'Configured Coop scout & intake engines to strictly require PAID opportunities');
    ''')

    conn.commit()
    conn.close()
    print("[+] Policy Updated: Coop is now locked to PAID_ONLY opportunities.")

if __name__ == "__main__":
    enforce_paid_only()
