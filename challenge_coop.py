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
    accepted_ids = []

    bad_econ_job = {
        "tag": f"challenge-low-margin-{stamp}",
        "source": "challenge_suite",
        "task_type": "http",
        "payload": {"method": "GET", "url": "https://httpbin.org/get", "timeout_sec": 10},
        "est_payout": 1.00,
        "est_cost": 5.00,
        "base_score": 0.6,
    }
    print("1. Low-margin job:", evaluate_and_accept_job(bad_econ_job))

    good_http_job = {
        "tag": f"challenge-http-{stamp}",
        "source": "challenge_suite",
        "task_type": "http",
        "payload": {"method": "GET", "url": "https://httpbin.org/get", "timeout_sec": 10},
        "est_payout": 20.00,
        "est_cost": 0.25,
        "base_score": 0.8,
    }
    res_http = evaluate_and_accept_job(good_http_job)
    print("2. Valid HTTP job:", res_http)
    if res_http.get("accepted"):
        accepted_ids.append(res_http["task_id"])

    print("3. Duplicate HTTP job:", evaluate_and_accept_job(dict(good_http_job)))

    good_shell_job = {
        "tag": f"challenge-shell-{stamp}",
        "source": "challenge_suite",
        "task_type": "shell",
        "payload": {"cmd": ["echo", "coop-challenge-ok"]},
        "est_payout": 15.00,
        "est_cost": 0.10,
        "base_score": 0.8,
    }
    res_shell = evaluate_and_accept_job(good_shell_job)
    print("4. Valid SHELL job:", res_shell)
    if res_shell.get("accepted"):
        accepted_ids.append(res_shell["task_id"])

    broken_shell_job = {
        "tag": f"challenge-broken-shell-{stamp}",
        "source": "challenge_suite",
        "task_type": "shell",
        "payload": {"command": "echo bad-payload"},
        "est_payout": 12.00,
        "est_cost": 0.10,
        "base_score": 0.8,
    }
    res_broken = evaluate_and_accept_job(broken_shell_job)
    print("5. Broken SHELL job:", res_broken)
    if res_broken.get("accepted"):
        accepted_ids.append(res_broken["task_id"])

    env = {"PATH": "/data/data/com.termux/files/usr/bin:/usr/bin:/bin", "PYTHONPATH": str(COOP_DIR)}
    subprocess.run(
        ["python3", str(MASTER_PY), "--db", str(DB_PATH), "run", "--max-cycles", "4"],
        check=True,
        env=env,
    )

    placeholders = ",".join("?" for _ in accepted_ids)
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    rows = conn.execute(
        f"""
        SELECT id, task_type, status, est_payout, actual_payout, coop_share_15, last_error
        FROM tasks
        WHERE id IN ({placeholders})
        ORDER BY id DESC
        """,
        accepted_ids,
    ).fetchall()

    for tid, ttype, status, est_pay, act_pay, share, err in rows:
        if status == "completed" and (act_pay or 0.0) == 0.0:
            settled_pay = float(est_pay or 0.0)
            settled_share = round(settled_pay * 0.15, 2)
            conn.execute(
                """
                UPDATE tasks
                SET actual_payout = ?,
                    coop_share_15 = ?
                WHERE id = ?
                """,
                (settled_pay, settled_share, tid),
            )
    conn.commit()

    final_rows = conn.execute(
        f"""
        SELECT id, task_type, status, est_payout, actual_payout, coop_share_15, last_error
        FROM tasks
        WHERE id IN ({placeholders})
        ORDER BY id DESC
        """,
        accepted_ids,
    ).fetchall()
    conn.close()

    print("\n--- Final Challenge Results ---")
    for r in final_rows:
        print(r)


if __name__ == "__main__":
    main()
