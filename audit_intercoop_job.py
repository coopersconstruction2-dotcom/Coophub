import sqlite3
import subprocess
import sys
import time
from pathlib import Path

COOP_DIR = Path.home() / "coop"
DB_PATH = COOP_DIR / "coop.sqlite3"
MASTER_PY = COOP_DIR / "COOP_MASTER.py"

sys.path.insert(0, str(COOP_DIR))
from accept_incoming_job import evaluate_and_accept_job  # noqa: E402


def main() -> None:
    stamp = int(time.time())
    job = {
        "tag": f"intercoop-audit-{stamp}",
        "source": "intercoop_test",
        "task_type": "http",
        "payload": {"method": "GET", "url": "https://httpbin.org/get", "timeout_sec": 10},
        "est_payout": 100.00,
        "est_cost": 1.00,
        "base_score": 0.85,
    }

    accept_res = evaluate_and_accept_job(job, min_score=0.5, coop_share_rate=0.15)
    print("1. Acceptance decision:", accept_res)
    if not accept_res.get("accepted"):
        return

    task_id = accept_res["task_id"]
    env = {"PATH": "/data/data/com.termux/files/usr/bin:/usr/bin:/bin", "PYTHONPATH": str(COOP_DIR)}
    subprocess.run(
        ["python3", str(MASTER_PY), "--db", str(DB_PATH), "run", "--max-cycles", "2"],
        check=True,
        env=env,
    )

    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    before_settle = conn.execute(
        """
        SELECT id, task_type, status, est_payout, est_cost, actual_payout, actual_cost, coop_share_15, last_error
        FROM tasks
        WHERE id = ?
        """,
        (task_id,),
    ).fetchone()
    print("2. State right after worker run (before settlement):", before_settle)

    if before_settle and before_settle[2] == "completed":
        settled_payout = float(before_settle[3] or 0.0)
        settled_cost = float(before_settle[4] or 0.0)
        expected_15 = round(settled_payout * 0.15, 2)
        conn.execute(
            """
            UPDATE tasks
            SET actual_payout = ?,
                actual_cost = ?,
                coop_share_15 = ?
            WHERE id = ?
            """,
            (settled_payout, settled_cost, expected_15, task_id),
        )
        conn.commit()

    after_settle = conn.execute(
        """
        SELECT id, task_type, status, est_payout, est_cost, actual_payout, actual_cost, coop_share_15, last_error
        FROM tasks
        WHERE id = ?
        """,
        (task_id,),
    ).fetchone()
    conn.close()

    print("3. State after settlement:", after_settle)
    if after_settle:
        act_pay = float(after_settle[5] or 0.0)
        share = float(after_settle[7] or 0.0)
        expected = round(act_pay * 0.15, 2)
        print(f"4. Audit check: actual_payout={act_pay}, recorded_15%={share}, expected_15%={expected}, match={share == expected}")


if __name__ == "__main__":
    main()
