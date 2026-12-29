#!/usr/bin/env python3
import sys
import json
import sqlite3
import time
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"

def run_tool(tool_code, payload):
    print(f"[*] Executing {tool_code} -> {payload}")
    if tool_code == "FIN_VAL_01":
        prospect_val = payload.get("estimated_arr", 100000.0)
        return {"val_multiple": 4.5, "npv": prospect_val * 4.5, "terms": "Custom Enterprise Licensing & Data Integration"}
    if tool_code == "LEG_CON_02":
        return {"liability_score": 0.0, "tx_ramp_compliant": True, "status": "APPROVED"}
    if tool_code == "DEAL_STR_03":
        npv = payload.get("val_multiple", 4.5) * 50000.0
        return {"deal_structure": {"pilot": f"${int(npv * 0.2):,}/30-day", "annual_recurring": f"${int(npv):,}/yr"}}
    if tool_code == "RISK_AUD_04":
        return {"safety_rating": "PASS", "approval_required": True}
    if tool_code == "ENT_OUT_05":
        target = payload.get("target_entity", "Enterprise Lead")
        terms = payload.get("deal_terms", {})
        pitch_body = f"Executive Proposal for {target}: Staged pilot terms at {terms.get('pilot')} and annual licensing at {terms.get('annual_recurring')}."
        return {"executive_pitch": pitch_body, "status": "DRAFTED"}
    if tool_code == "DISP_AUD_06":
        return {"audit_status": "RECONCILED", "reconciled": True}
    return {}

def execute_dynamic_deal(target_name, target_url, estimated_arr=100000.0):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")

    deal_uuid = f"DEAL-EXEC-{int(time.time())}"
    print(f"[+] Processing Dynamic Enterprise Deal for: {target_name} ({target_url})")

    val = run_tool("FIN_VAL_01", {"estimated_arr": estimated_arr})
    legal = run_tool("LEG_CON_02", {"contract_text": val["terms"]})
    deal = run_tool("DEAL_STR_03", {"val_multiple": val["val_multiple"]})
    risk = run_tool("RISK_AUD_04", {"action_type": "enterprise_outreach", "target_url": target_url})

    if risk["safety_rating"] == "PASS":
        pitch = run_tool("ENT_OUT_05", {"target_entity": target_name, "deal_terms": deal["deal_structure"]})
        audit = run_tool("DISP_AUD_06", {"task_id": deal_uuid})

        deal_structure_json = json.dumps({
            "pilot_terms": deal["deal_structure"]["pilot"],
            "annual_recurring": deal["deal_structure"]["annual_recurring"],
            "executive_pitch": pitch["executive_pitch"],
            "legal_status": legal["status"]
        })

        query = "INSERT OR REPLACE INTO coop_executive_decisions (deal_uuid, target_entity, strategic_intent, valuation_model, risk_score, deal_structure_json, approval_gate) VALUES (?, ?, ?, ?, ?, ?, 'staged_for_owner_review');"
        cur.execute(query, (deal_uuid, target_name, "Enterprise Technology Licensing", f"NPV: ${val['npv']:,.2f}", risk.get("liability_score", 0.0), deal_structure_json))

        decision_id = cur.lastrowid

        audit_query = "INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes) VALUES (?, 'intake', 'staged_for_owner_review', 'dynamic_deal_runner', ?);"
        cur.execute(audit_query, (decision_id, f"Logged decision entry for {target_name}"))

        conn.commit()
        print(f"[+] Decision record saved to coop_executive_decisions (ID: {decision_id}).")

    conn.close()

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "Acme Global Tech"
    url = sys.argv[2] if len(sys.argv) > 2 else "https://acme.example.com"
    arr = float(sys.argv[3]) if len(sys.argv) > 3 else 150000.0
    execute_dynamic_deal(name, url, arr)