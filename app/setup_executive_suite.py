#!/usr/bin/env python3
import sqlite3
import json
import time
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "coop" / "app" / "coop.sqlite3"

def init_executive_toolkit_schema(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    
    # 1. Executive Master Tools Inventory
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_business_tools (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tool_code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category TEXT NOT NULL, -- 'financial', 'legal_contract', 'deal_structuring', 'risk_audit', 'enterprise_outreach'
        description TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 2. Executive Decision Engine & Reasoning Log
    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_executive_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        deal_uuid TEXT UNIQUE NOT NULL,
        target_entity TEXT NOT NULL,
        strategic_intent TEXT NOT NULL,
        valuation_model TEXT,
        risk_score REAL DEFAULT 0.0,
        deal_structure_json TEXT, -- Terms, milestone payouts, IP licensing model
        approval_gate TEXT DEFAULT 'staged_for_owner_review',
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Seed 6 Core Executive Business Tools
    tools = [
        ('FIN_VAL_01', 'Enterprise Valuation & ROI Engine', 'financial', 'Calculates ARR multiples, net present value, and enterprise licensing revenue models.'),
        ('LEG_CON_02', 'Contract & IP Guardrail Audit', 'legal_contract', 'Verifies TX-RAMP Level 2, indemnification, IP ownership, and zero-liability terms.'),
        ('DEAL_STR_03', 'Strategic M&A & Licensing Structurer', 'deal_structuring', 'Builds milestone-based cashout, buyout, and recurring royalty deal structures.'),
        ('RISK_AUD_04', 'Executive Threat & Compliance Radar', 'risk_audit', 'Evaluates deliverability, bot-detection risks, account caps, and governance bounds.'),
        ('ENT_OUT_05', 'Fortune 500 Enterprise Pitch Generator', 'enterprise_outreach', 'Drafts tailored C-suite executive briefings matching target pain points to Coop capabilities.'),
        ('DISP_AUD_06', 'High-Volume Audit & Queue Reconciliation', 'execution_governance', 'Ensures 100% row-count reconciliation, dead-letter recovery, and audit tracking.')
    ]
    
    cur.executemany('''
    INSERT OR REPLACE INTO coop_business_tools (tool_code, name, category, description)
    VALUES (?, ?, ?, ?)
    ''', tools)
    
    conn.commit()
    conn.close()
    print("Executive toolkit & decision schema initialized successfully.")

if __name__ == "__main__":
    init_executive_toolkit_schema(DB_PATH)
