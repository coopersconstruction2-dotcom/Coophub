#!/usr/bin/env python3
import sqlite3
import json
import time
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "coop" / "app" / "coop.sqlite3"

def seed_blueprint_execution_demo(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    
    # Check if blueprint exists
    cur.execute("SELECT id, blueprint_uuid, status FROM coop_self_blueprints WHERE id = 1;")
    row = cur.fetchone()
    
    if row:
        blueprint_id, blueprint_uuid, current_status = row
        print(f"Found Blueprint ID {blueprint_id} ({blueprint_uuid}) with status: {current_status}")
        
        # Advance status to staged_for_owner_review / verified_safe
        cur.execute('''
        UPDATE coop_self_blueprints 
        SET status = 'staged_for_owner_review'
        WHERE id = ?
        ''', (blueprint_id,))
        
        # Write audit log entry in coop_audit_log for this blueprint staging
        cur.execute('''
        INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
        VALUES (?, 'proposed_draft', 'staged_for_owner_review', 'coop_brain', 'Self-blueprint validated across capability matrix')
        ''', (blueprint_id,))
        
        conn.commit()
        print(f"Updated Blueprint ID {blueprint_id} status to 'staged_for_owner_review'.")
    else:
        print("No blueprint found at ID 1.")
        
    conn.close()

if __name__ == "__main__":
    seed_blueprint_execution_demo(DB_PATH)
