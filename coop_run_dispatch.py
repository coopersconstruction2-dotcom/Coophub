import json
import sqlite3
import sys


def run_one(dispatch_id: str, db_path: str = "coop.sqlite3") -> None:
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        """SELECT id, assignee, task_type, scope, status, requires_approval, payload_json
           FROM task_dispatches WHERE id = ?""",
        (dispatch_id,),
    ).fetchone()
    if not row:
        raise SystemExit(f"Dispatch not found: {dispatch_id}")

    did, assignee, task_type, scope, status, req_approval, payload_json = row
    if req_approval and status != "approved":
        raise SystemExit(f"Dispatch {did} requires approval (current status={status}).")

    payload = json.loads(payload_json)
    with conn:
        conn.execute("UPDATE task_dispatches SET status = 'running' WHERE id = ?", (did,))

    # Safe local execution stub: draft/prep only, no external posting or payouts
    result = {
        "dispatch_id": did,
        "assignee": assignee,
        "task_type": task_type,
        "scope": scope,
        "payload": payload,
        "mode": "dry_draft_only",
    }

    with conn:
        conn.execute("UPDATE task_dispatches SET status = 'completed' WHERE id = ?", (did,))

    print("COMPLETED:", json.dumps(result, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 coop_run_dispatch.py <dispatch_id>")
    run_one(sys.argv[1])
