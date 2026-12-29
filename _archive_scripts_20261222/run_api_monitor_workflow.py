import argparse
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

COOP_DIR = Path.home() / "coop"
DB_PATH = COOP_DIR / "coop.sqlite3"
MASTER_PY = COOP_DIR / "COOP_MASTER.py"

sys.path.insert(0, str(COOP_DIR))
from coop_scout import CoopScout, score_opportunity  # noqa: E402


def run_workflow(
    url: str = "https://httpbin.org/get",
    est_payout: float = 25.00,
    est_cost: float = 0.50,
    actual_payout: float = 25.00,
    actual_cost: float = 0.20,
    timeout_sec: int = 10,
) -> None:
    scored = score_opportunity({"est_payout": est_payout, "est_cost": est_cost}, base_score=0.75)
    scout = CoopScout(str(DB_PATH), min_score=0.5)
    tag = f"api-monitor-{int(time.time())}"

    enq = scout.enqueue_task(
        "http",
        "client_workflow",
        tag,
        {"method": "GET", "url": url, "timeout_sec": timeout_sec},
    )
    print("Enqueued:", enq)

    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    task_id = conn.execute("SELECT id FROM tasks ORDER BY id DESC LIMIT 1").fetchone()[0]
    conn.execute(
        """
        UPDATE tasks
        SET priority = ?,
            est_payout = ?,
            est_cost = ?
        WHERE id = ?
        """,
        (int(scored["priority"]), scored["est_payout"], scored["est_cost"], task_id),
    )
    conn.commit()
    conn.close()

    env = {"PATH": "/data/data/com.termux/files/usr/bin:/usr/bin:/bin", "PYTHONPATH": str(COOP_DIR)}
    subprocess.run(
        ["python3", str(MASTER_PY), "--db", str(DB_PATH), "run", "--max-cycles", "2"],
        check=True,
        env=env,
    )

    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    row = conn.execute("SELECT status, last_error FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row and row[0] == "completed":
        conn.execute(
            """
            UPDATE tasks
            SET actual_payout = ?,
                actual_cost = ?
            WHERE id = ?
            """,
            (actual_payout, actual_cost, task_id),
        )
        conn.commit()

    settled = conn.execute(
        """
        SELECT
            id,
            task_type,
            status,
            priority,
            est_payout,
            est_cost,
            ROUND(est_payout - est_cost, 2) AS est_net,
            actual_payout,
            actual_cost,
            ROUND(actual_payout - actual_cost, 2) AS actual_net,
            last_error
        FROM tasks
        WHERE id = ?
        """,
        (task_id,),
    ).fetchone()
    conn.close()
    print("Settled workflow:", settled)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a profit-tracked HTTP monitor task through Coop.")
    parser.add_argument("--url", default="https://httpbin.org/get", help="Target HTTP GET URL")
    parser.add_argument("--est-payout", type=float, default=25.00, help="Estimated payout")
    parser.add_argument("--est-cost", type=float, default=0.50, help="Estimated cost")
    parser.add_argument("--actual-payout", type=float, default=25.00, help="Actual settled payout")
    parser.add_argument("--actual-cost", type=float, default=0.20, help="Actual settled cost")
    parser.add_argument("--timeout-sec", type=int, default=10, help="HTTP timeout in seconds")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_workflow(
        url=args.url,
        est_payout=args.est_payout,
        est_cost=args.est_cost,
        actual_payout=args.actual_payout,
        actual_cost=args.actual_cost,
        timeout_sec=args.timeout_sec,
    )
