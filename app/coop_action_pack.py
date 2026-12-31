#!/usr/bin/env python3
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"
EXPORT_DIR = Path.home() / "coop" / "outbox"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def ensure_tables(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS coop_outreach_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,
            deal_uuid TEXT UNIQUE,
            target_entity TEXT,
            channel_type TEXT,
            proposal_text TEXT,
            approval_status TEXT DEFAULT 'pending_owner_approval',
            created_at TEXT,
            approved_at TEXT
        );
        """
    )
    conn.commit()


def stage_outreach_from_decisions(conn):
    ensure_tables(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT d.id, d.deal_uuid, d.target_entity, d.deal_structure_json, t.id, t.channel_type
        FROM coop_executive_decisions d
        LEFT JOIN coop_pipeline_tasks t
            ON d.deal_uuid = ('DEAL-' || t.task_uuid)
        WHERE d.approval_gate = 'approved';
        """
    )
    rows = cur.fetchall()
    added = 0
    now = datetime.now(timezone.utc).isoformat()

    for _, deal_uuid, target_entity, struct_json, task_id, channel_type in rows:
        exists = cur.execute(
            "SELECT 1 FROM coop_outreach_queue WHERE deal_uuid = ?;",
            (deal_uuid,),
        ).fetchone()
        if exists:
            continue

        pitch = ""
        if struct_json:
            try:
                data = json.loads(struct_json)
                pitch = data.get("executive_pitch", "")
            except json.JSONDecodeError:
                pitch = ""

        cur.execute(
            """
            INSERT INTO coop_outreach_queue
            (task_id, deal_uuid, target_entity, channel_type, proposal_text, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending_owner_approval', ?);
            """,
            (
                task_id,
                deal_uuid,
                target_entity,
                channel_type or "youtube_ai_gig",
                pitch,
                now,
            ),
        )
        added += 1

    conn.commit()
    return added


def approve_and_export(conn, limit=10):
    ensure_tables(conn)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    cur = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()

    rows = cur.execute(
        """
        SELECT id, deal_uuid, target_entity, proposal_text
        FROM coop_outreach_queue
        WHERE approval_status = 'pending_owner_approval'
        ORDER BY id ASC
        LIMIT ?;
        """,
        (limit,),
    ).fetchall()

    exported_files = []
    for q_id, deal_uuid, target_entity, pitch in rows:
        safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in deal_uuid)
        out_file = EXPORT_DIR / f"{safe_name}.txt"
        out_file.write_text(pitch or f"Target: {target_entity}\nDeal: {deal_uuid}\n")
        cur.execute(
            """
            UPDATE coop_outreach_queue
            SET approval_status = 'approved_for_manual_send',
                approved_at = ?
            WHERE id = ?;
            """,
            (now, q_id),
        )
        cur.execute(
            """
            INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
            SELECT COALESCE(task_id, 0), 'dispatched_and_active', 'approved_for_manual_send', 'owner_cli', ?
            FROM coop_outreach_queue WHERE id = ?;
            """,
            (f"Approved & exported outreach draft to {out_file}", q_id),
        )
        exported_files.append(str(out_file))

    conn.commit()
    return exported_files


def print_status(conn):
    ensure_tables(conn)
    cur = conn.cursor()

    task_states = cur.execute(
        "SELECT current_state, COUNT(*) FROM coop_pipeline_tasks GROUP BY current_state;"
    ).fetchall()
    decisions_count = cur.execute("SELECT COUNT(*) FROM coop_executive_decisions;").fetchone()[0]
    queue_states = cur.execute(
        "SELECT approval_status, COUNT(*) FROM coop_outreach_queue GROUP BY approval_status;"
    ).fetchall()

    print("=== COOP PIPELINE STATUS ===")
    for state, cnt in task_states:
        print(f"  Task state [{state}]: {cnt}")
    print(f"  Executive decisions: {decisions_count}")
    for status, cnt in queue_states:
        print(f"  Outreach queue [{status}]: {cnt}")


def main():
    parser = argparse.ArgumentParser(description="Coop local execution & approval helper")
    parser.add_argument("--status", action="store_true", help="Show pipeline & queue counts")
    parser.add_argument("--stage", action="store_true", help="Stage approved decisions into outreach queue")
    parser.add_argument("--approve-export", type=int, metavar="N", help="Approve & export next N queued drafts")
    args = parser.parse_args()


    conn = get_conn()
    try:
        if args.stage:
            added = stage_outreach_from_decisions(conn)
            print(f"[+] Staged {added} new outreach drafts into coop_outreach_queue.")
        if args.approve_export is not None:
            files = approve_and_export(conn, args.approve_export)
            print(f"[+] Approved & exported {len(files)} draft(s) to {EXPORT_DIR}:")
            for f in files:
                print(f"    - {f}")
        if args.status or (not args.stage and args.approve_export is None):
            print_status(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
