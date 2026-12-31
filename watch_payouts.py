import sqlite3
import time
from pathlib import Path
from cashout_queue import init_payout_queue, stage_and_notify_task

DB_PATH = Path(__file__).resolve().parent / "/data/data/com.termux/files/home/coop/coop.sqlite3"


def poll_once(open_cashapp: bool = False) -> int:
    init_payout_queue(DB_PATH)
    staged_count = 0
    with sqlite3.connect(DB_PATH) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            """
            SELECT t.*
            FROM tasks t
            LEFT JOIN payout_queue q
              ON q.idempotency_key = ('coop.sqlite3:task:' || t.id)
            WHERE t.status = 'completed'
              AND COALESCE(t.actual_payout, 0) > 0
              AND COALESCE(LOWER(t.task_type), '') != 'noop'
              AND q.id IS NULL
            ORDER BY t.id
            """
        ).fetchall()

    for r in rows:
        res = stage_and_notify_task(dict(r), db_path=DB_PATH, open_cashapp=open_cashapp)
        if res.get("staged"):
            staged_count += 1
    return staged_count


if __name__ == "__main__":
    while True:
        poll_once(open_cashapp=False)
        time.sleep(5)
