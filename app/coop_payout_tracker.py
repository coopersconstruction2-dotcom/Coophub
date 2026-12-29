import argparse
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.environ.get("COOP_WORK_DB", str(Path.home() / ".coop" / "work_driver.sqlite3")))


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def list_ready(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        """
        SELECT id, platform, title, rate, payout_method, status, updated_at
        FROM work_orders
        WHERE status IN ('ready_for_submit', 'completed')
        ORDER BY id ASC
        """
    ).fetchall()
    if not rows:
        print("No ready_for_submit or completed work_orders found.")
        return
    for row_id, platform, title, rate, method, status, updated_at in rows:
        print(
            f"id={row_id} | status={status} | rate={rate or '-'} | "
            f"method={method or '-'} | platform={platform or '-'} | "
            f"title={title!r} | updated={updated_at or '-'}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="View or mark completed/paid work_orders.")
    parser.add_argument("--list", action="store_true", help="List ready_for_submit and completed items.")
    parser.add_argument("--id", type=int, help="Work order ID to update.")
    parser.add_argument("--paid-amount", type=str, help="Recorded payout amount (e.g., '$25').")
    parser.add_argument("--apply", action="store_true", help="Persist update to SQLite.")
    args = parser.parse_args()

    if not DB_PATH.exists():
        print(f"Missing database: {DB_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)

    if args.list or not args.id:
        list_ready(conn)
        conn.close()
        return

    row = conn.execute("SELECT id, title, status, evidence FROM work_orders WHERE id = ?", (args.id,)).fetchone()
    if not row:
        print(f"Work order id={args.id} not found.")
        conn.close()
        sys.exit(1)

    row_id, title, old_status, evidence = row
    ts = now_utc()
    paid_tag = f" | payout_recorded={args.paid_amount} @ {ts}" if args.paid_amount else f" | completed_marked @ {ts}"
    new_evidence = f"{evidence or ''}{paid_tag}".strip(" |")

    print(f"[{'APPLY' if args.apply else 'DRY-RUN'}] id={row_id} title={title!r}: {old_status} -> completed{paid_tag}")
    if args.apply:
        conn.execute(
            "UPDATE work_orders SET status = 'completed', evidence = ?, updated_at = ? WHERE id = ?",
            (new_evidence, ts, row_id),
        )
        conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
