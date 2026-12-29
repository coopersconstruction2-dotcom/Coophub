#!/usr/bin/env python3
import sqlite3
import json
import os
import time
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "coop" / "app" / "coop.sqlite3"

def init_governance_schema(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_pipeline_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_uuid TEXT UNIQUE NOT NULL,
        target_name TEXT NOT NULL,
        channel_type TEXT NOT NULL,
        target_url TEXT,
        current_state TEXT NOT NULL DEFAULT 'discovered',
        payload_json TEXT,
        attachments_json TEXT,
        requires_approval INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER NOT NULL,
        from_state TEXT NOT NULL,
        to_state TEXT NOT NULL,
        triggered_by TEXT NOT NULL,
        notes TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(task_id) REFERENCES coop_pipeline_tasks(id)
    )
    ''')
    
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_dead_letter_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER NOT NULL,
        error_stage TEXT NOT NULL,
        error_message TEXT NOT NULL,
        retry_count INTEGER DEFAULT 0,
        resolved INTEGER DEFAULT 0,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(task_id) REFERENCES coop_pipeline_tasks(id)
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Governance schema initialized successfully in coop.sqlite3.")

if __name__ == "__main__":
    init_governance_schema(DB_PATH)
