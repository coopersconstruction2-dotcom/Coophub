#!/usr/bin/env python3
import sqlite3
import json
import time
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "coop" / "app" / "coop.sqlite3"

def init_self_evolution_engine(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    
    # 1. Tool Capability Matrix (Self-Inspection)
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_tool_capabilities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tool_code TEXT UNIQUE NOT NULL,
        input_schema_json TEXT NOT NULL,
        output_schema_json TEXT NOT NULL,
        chainable_tools_json TEXT, -- Which tools this tool can feed into
        version TEXT DEFAULT '1.0.0',
        last_inspected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(tool_code) REFERENCES coop_business_tools(tool_code)
    )
    ''')
    
    # 2. Autonomous Architecture & Expansion Blueprints
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_self_blueprints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        blueprint_uuid TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        target_capability TEXT NOT NULL,
        required_tools_json TEXT NOT NULL,
        proposed_code_spec TEXT NOT NULL,
        risk_evaluation_json TEXT NOT NULL,
        status TEXT DEFAULT 'proposed_draft', -- 'proposed_draft', 'verified_safe', 'staged_for_owner_review'
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Seed capabilities for the 6 core tools
    capabilities = [
        ('FIN_VAL_01', '{"prospect_id": "int", "asking_price": "float"}', '{"val_multiple": "float", "npv": "float"}', '["DEAL_STR_03"]'),
        ('LEG_CON_02', '{"contract_text": "string"}', '{"liability_score": "float", "tx_ramp_compliant": "bool"}', '["RISK_AUD_04"]'),
        ('DEAL_STR_03', '{"val_multiple": "float"}', '{"deal_structure": "object"}', '["ENT_OUT_05"]'),
        ('RISK_AUD_04', '{"action_type": "string", "target_url": "string"}', '{"safety_rating": "string", "approval_required": "bool"}', '["DISP_AUD_06"]'),
        ('ENT_OUT_05', '{"target_entity": "string", "deal_terms": "object"}', '{"executive_pitch": "string"}', '["DISP_AUD_06"]'),
        ('DISP_AUD_06', '{"task_id": "int"}', '{"audit_status": "string", "reconciled": "bool"}', '[]')
    ]
    
    cur.executemany('''
    INSERT OR REPLACE INTO coop_tool_capabilities 
    (tool_code, input_schema_json, output_schema_json, chainable_tools_json)
    VALUES (?, ?, ?, ?)
    ''', capabilities)
    
    conn.commit()
    conn.close()
    print("Self-evolution and capability schema initialized successfully.")

if __name__ == "__main__":
    init_self_evolution_engine(DB_PATH)
