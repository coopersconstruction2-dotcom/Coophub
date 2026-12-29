import argparse
import hashlib
import json
import sqlite3
import time
from pathlib import Path

from cashout_queue import stage_and_notify_task

COOP_DIR = Path.home() / "coop"
DB_PATH = COOP_DIR / "coop.sqlite3"


def ensure_schema(conn: sqlite3.Connection) -> set[str]:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()}
    if "coop_share_15" not in cols:
        conn.execute("ALTER TABLE tasks ADD COLUMN coop_share_15 REAL DEFAULT 0.0")
        conn.commit()
        cols.add("coop_share_15")
    return cols


def record_completed_partner_job(
    partner: str,
    tag: str,
    actual_payout: float,
    actual_cost: float = 0.0,
    share_rate: float = 0.15,
    task_type: str = "http",
    notes: str = "",
    open_cashapp: bool = False,
) -> dict:
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    cols = ensure_schema(conn)

    payload_obj = {"partner": partner, "tag": tag, "notes": notes}
    idem_key = hashlib.sha256(
        f"{task_type}:{partner}:{tag}:{json.dumps(payload_obj, sort_keys=True)}".encode("utf-8")
    ).hexdigest()

    if "idempotency_key" in cols:
        existing = conn.execute(
            "SELECT id, status, actual_payout, actual_cost, coop_share_15 FROM tasks WHERE idempotency_key = ?",
            (idem_key,),
        ).fetchone()
        if existing:
            conn.close()
            return {"inserted": False, "existing_row": existing}

    coop_share = round(actual_payout * share_rate, 2)
    now = time.time()

    candidate_values = {
        "task_type": task_type,
        "tag": f"{partner}:{tag}",
        "payload_json": json.dumps(payload_obj),
        "idempotency_key": idem_key,
        "status": "completed",
        "priority": 80,
        "est_payout": actual_payout,
        "est_cost": actual_cost,
        "actual_payout": actual_payout,
        "actual_cost": actual_cost,
        "coop_share_15": coop_share,
        "created_at": now,
        "updated_at": now,
    }

    insert_cols = [c for c in candidate_values if c in cols]
    placeholders = ", ".join("?" for _ in insert_cols)
    sql = f"INSERT INTO tasks ({', '.join(insert_cols)}) VALUES ({placeholders})"
    conn.execute(sql, [candidate_values[c] for c in insert_cols])
    conn.commit()
    task_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    totals = conn.execute(
        """
        SELECT
            COUNT(*),
            ROUND(COALESCE(SUM(actual_payout), 0.0), 2),
            ROUND(COALESCE(SUM(actual_cost), 0.0), 2),
            ROUND(COALESCE(SUM(coop_share_15), 0.0), 2)
        FROM tasks
        WHERE status = 'completed'
        """
    ).fetchone()
    conn.close()

    staged_info = stage_and_notify_task(
        {
            "id": task_id,
            "status": "completed",
            "task_type": task_type,
            "actual_payout": actual_payout,
            "actual_cost": actual_cost,
            "coop_share_15": coop_share,
        },
        db_path=DB_PATH,
        source_db_label=DB_PATH.name,
        mode="live",
        open_cashapp=open_cashapp,
    )

    return {
        "inserted": True,
        "task_id": task_id,
        "partner": partner,
        "tag": tag,
        "actual_payout": actual_payout,
        "actual_cost": actual_cost,
        "coop_share": coop_share,
        "payout_staged": staged_info,
        "completed_totals": {
            "count": totals[0],
            "actual_payout": totals[1],
            "actual_cost": totals[2],
            "coop_share_15": totals[3],
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Log a completed external partner/client payout with 15% Coop share.")
    parser.add_argument("--partner", required=True, help="Partner or client name")
    parser.add_argument("--tag", required=True, help="Job or batch tag")
    parser.add_argument("--payout", type=float, required=True, help="Completed job payout")
    parser.add_argument("--cost", type=float, default=0.0, help="Execution cost")
    parser.add_argument("--share-rate", type=float, default=0.15, help="Coop share rate (default 0.15)")
    parser.add_argument("--task-type", default="http", help="Task type (e.g., http, shell, noop)")
    parser.add_argument("--notes", default="", help="Optional notes")
    parser.add_argument("--open-cashapp", action="store_true", help="Open Cash App URL when staged")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = record_completed_partner_job(
        partner=args.partner,
        tag=args.tag,
        actual_payout=args.payout,
        actual_cost=args.cost,
        share_rate=args.share_rate,
        task_type=args.task_type,
        notes=args.notes,
        open_cashapp=args.open_cashapp,
    )
    print(result)
