import sqlite3
import subprocess
from coop_engine import DB_PATH, init_db


def show_status() -> None:
    init_db()
    print("=== COOP RUNTIME STATUS ===")
    ps = subprocess.run(["ps", "-ef"], capture_output=True, text=True)
    coop_procs = [
        line for line in ps.stdout.splitlines()
        if "coop" in line.lower() and "coop_status.py" not in line
    ]
    print(f"Active Coop processes: {len(coop_procs)}")
    for line in coop_procs[:10]:
        print(" ", line)

    with sqlite3.connect(DB_PATH) as conn:
        counts = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM tasks GROUP BY status"
        ).fetchall()
        print("\nTask counts by status:")
        for status, cnt in counts:
            print(f"  {status}: {cnt}")

        logs = conn.execute(
            "SELECT created_at, task_id, event, detail FROM action_logs ORDER BY id DESC LIMIT 8"
        ).fetchall()
        print("\nRecent events:")
        for created_at, task_id, event, detail in logs:
            print(f"  [{created_at}] task={task_id} {event}: {detail}")


if __name__ == "__main__":
    show_status()
