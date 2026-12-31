#!/usr/bin/env python3
import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"

def expand_and_manage_decision(decision_id=1, action="review"):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")

    cur.execute(
        """
        SELECT deal_uuid, target_entity, strategic_intent, valuation_model, deal_structure_json, approval_gate
        FROM coop_executive_decisions WHERE id = ?;
        """,
        (decision_id,),
    )
    row = cur.fetchone()
    if not row:
        print(f"[-] Decision ID {decision_id} not found.")
        conn.close()
        return

    deal_uuid, target_name, strategic_intent, valuation_model, structure_json, current_gate = row
    deal_data = json.loads(structure_json)

    letter_text = f"""Dear Executive Leadership at {target_name},

Re: Strategic Technology Licensing & Enterprise Integration Proposal

I am reaching out regarding a strategic partnership between {target_name} and Coop Edge Runtime Systems.

Our local-first Python/SQLite edge agent architecture and enterprise data reconciliation models are engineered for high-availability environments requiring zero-trust privacy, Texas DIR TX-RAMP Level 2 alignment, and dead-letter queue resilience.

PROPOSED PARTNERSHIP STRUCTURE:
- Staged Evaluation Pilot: {deal_data.get('pilot_terms')} (Full technical audit & sandbox deployment)
- Enterprise Licensing  : {deal_data.get('annual_recurring')} (Unlimited node deployment & ongoing updates)

This proposal aligns with local-first security guardrails, owner key controls, and explicit approval gates. I welcome 15 minutes with your Cloud Architecture or Business Operations team to walk through our technical benchmarks.

Sincerely,

Steven Cooper
Founder & Lead Architect, Coop Systems"""

    print("\n=======================================================")
    print("       EXECUTIVE DECISION & PROPOSAL BRIEF")
    print("=======================================================")
    print(f"Deal UUID        : {deal_uuid}")
    print(f"Target Entity    : {target_name}")
    print(f"Strategic Intent : {strategic_intent}")
    print(f"Valuation Model  : {valuation_model}")
    print(f"Legal Status     : {deal_data.get('legal_status', 'N/A')}")
    print(f"Current Gate     : {current_gate}")
    print("-------------------------------------------------------")
    print(f"Pilot Terms      : {deal_data.get('pilot_terms')}")
    print(f"Annual Licensing : {deal_data.get('annual_recurring')}")
    print("-------------------------------------------------------")
    print(letter_text)
    print("=======================================================\n")

    if action == "approve":
        cur.execute("UPDATE coop_executive_decisions SET approval_gate = 'approved' WHERE id = ?;", (decision_id,))
        task_uuid = f"TASK-{deal_uuid}"
        payload_json = json.dumps({
            "recipient": target_name,
            "subject": f"Executive Proposal: {target_name} & Coop Systems",
            "body": letter_text,
            "terms": deal_data,
        })
        cur.execute(
            """
            INSERT OR REPLACE INTO coop_pipeline_tasks
            (task_uuid, target_name, channel_type, current_state, payload_json, requires_approval)
            VALUES (?, ?, 'enterprise_letter', 'approved', ?, 0);
            """,
            (task_uuid, target_name, payload_json),
        )
        cur.execute(
            """
            INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
            VALUES (?, ?, 'approved', 'owner_approval', ?);
            """,
            (decision_id, current_gate, f"Owner explicitly approved deal & letter dispatch for {target_name}"),
        )
        conn.commit()
        print(f"[+] Decision ID {decision_id} APPROVED and staged in coop_pipeline_tasks as {task_uuid}.")
    elif action == "reject":
        cur.execute("UPDATE coop_executive_decisions SET approval_gate = 'rejected' WHERE id = ?;", (decision_id,))
        cur.execute(
            """
            INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
            VALUES (?, ?, 'rejected', 'owner_approval', ?);
            """,
            (decision_id, current_gate, f"Owner rejected deal proposal for {target_name}"),
        )
        conn.commit()
        print(f"[-] Decision ID {decision_id} REJECTED.")

    conn.close()

if __name__ == "__main__":
    dec_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    act = sys.argv[2] if len(sys.argv) > 2 else "review"
    expand_and_manage_decision(dec_id, act)
