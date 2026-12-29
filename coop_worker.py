import json
import sqlite3
import sys
from datetime import datetime, timezone


def process_approved(assignee: str | None = None, db_path: str = "coop.sqlite3") -> None:
    conn = sqlite3.connect(db_path)
    sql = """SELECT id, assignee, task_type, scope, payload_json
             FROM task_dispatches
             WHERE status = 'approved'"""
    params = []
    if assignee:
        sql += " AND assignee = ?"
        params.append(assignee)
    sql += " ORDER BY ts_utc ASC"

    rows = conn.execute(sql, params).fetchall()
    if not rows:
        print("No approved dispatches to process.")
        return

    for did, who, task_type, scope, payload_json in rows:
        payload = json.loads(payload_json)
        with conn:
            conn.execute("UPDATE task_dispatches SET status = 'running' WHERE id = ?", (did,))

        result = {
            "processed_at_utc": datetime.now(timezone.utc).isoformat(),
            "assignee": who,
            "task_type": task_type,
            "scope": scope,
            "dry_only": True,
            "summary": f"Prepared local output for {who} ({task_type}/{scope})",
            "payload_echo": payload,
        }
        with conn:
            conn.execute(
                "UPDATE task_dispatches SET status = 'completed', result_json = ? WHERE id = ?",
                (json.dumps(result, sort_keys=True), did),
            )
        print(f"Worker completed {did} for {who}.")


if __name__ == "__main__":
    who_arg = sys.argv[1] if len(sys.argv) > 1 else None
    process_approved(who_arg)
