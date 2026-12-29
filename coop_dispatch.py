import json
import sqlite3
import uuid
from datetime import datetime, timezone


def ensure_table(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS task_dispatches (
                   id TEXT PRIMARY KEY,
                   ts_utc TEXT NOT NULL,
                   assignee TEXT NOT NULL,
                   task_type TEXT NOT NULL,
                   scope TEXT NOT NULL,
                   status TEXT NOT NULL DEFAULT 'queued',
                   requires_approval INTEGER NOT NULL DEFAULT 1,
                   payload_json TEXT NOT NULL
               )"""
        )


def queue_dispatch(
    conn: sqlite3.Connection,
    assignee: str,
    task_type: str,
    scope: str,
    payload: dict,
    requires_approval: bool = True,
) -> str:
    ensure_table(conn)
    dispatch_id = f"disp-{uuid.uuid4().hex[:10]}"
    ts_utc = datetime.now(timezone.utc).isoformat()
    with conn:
        conn.execute(
            """INSERT INTO task_dispatches
               (id, ts_utc, assignee, task_type, scope, status, requires_approval, payload_json)
               VALUES (?, ?, ?, ?, ?, 'queued', ?, ?)""",
            (
                dispatch_id,
                ts_utc,
                assignee,
                task_type,
                scope,
                1 if requires_approval else 0,
                json.dumps(payload, sort_keys=True),
            ),
        )
    return dispatch_id


def main() -> None:
    conn = sqlite3.connect("coop.sqlite3")

    jobs = [
        (
            "off",
            "campaign_prep",
            "promo_drafting",
            {"target": "all_stars", "action": "prepare_ad_copy_and_tracking_codes", "auto_publish": False},
            True,
        ),
        (
            "coop",
            "paid_opportunities",
            "payout_propose",
            {"queue_filter": "status='ready'", "auto_settle": False, "ledger": "coop.sqlite3"},
            True,
        ),
        (
            "Super Buddy 71",
            "paid_opportunities",
            "opportunity_scout",
            {"mode": "research_and_shortlist", "auto_accept": False, "log_to": "attribution_events"},
            True,
        ),
    ]

    created = []
    for assignee, task_type, scope, payload, needs_approval in jobs:
        did = queue_dispatch(conn, assignee, task_type, scope, payload, needs_approval)
        created.append((did, assignee, task_type))

    print("Queued dispatches:", created)
    rows = conn.execute(
        "SELECT id, assignee, task_type, scope, status, requires_approval FROM task_dispatches ORDER BY ts_utc DESC LIMIT 10"
    ).fetchall()
    for r in rows:
        print(" ", r)


if __name__ == "__main__":
    main()
