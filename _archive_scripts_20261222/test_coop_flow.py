import os
import sqlite3
import tempfile
import time

from COOP_MASTER import init_db, replay_dlq
from coop_dispatcher import CoopDispatcher, now_ts
from coop_scout import CoopScout


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_coop.sqlite3")
        init_db(db_path)

        scout = CoopScout(db_path=db_path, min_score=0.5)
        stats1 = scout.scan_and_enqueue(
            [
                {"source": "board_a", "external_id": "job-1", "title": "Data entry workflow", "reward_usd": 12.0},
                {"source": "board_a", "external_id": "job-1", "title": "Duplicate job-1", "reward_usd": 12.0},
                {"source": "board_a", "external_id": "job-2", "title": "Short", "reward_usd": 0.0, "fit_score": 0.1},
            ]
        )
        assert stats1["enqueued"] == 1, f"Expected 1 enqueued, got {stats1}"
        assert stats1["duplicates"] == 1, f"Expected 1 duplicate, got {stats1}"
        assert stats1["rejected"] == 1, f"Expected 1 rejected, got {stats1}"

        # 1. Claim and complete job-1
        d1 = CoopDispatcher(db_path=db_path, worker_id="w-1", default_lease_seconds=30)
        task1 = d1.claim_task()
        assert task1 is not None and task1["payload"]["external_id"] == "job-1"
        assert d1.complete_task(task1["id"]) is True

        # 2. Expired lease recovery
        scout.enqueue_task("test_job", "board_b", "job-expired", {"step": 1}, max_attempts=3)
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            UPDATE tasks
            SET status = 'leased', worker_id = 'dead-worker', lease_expires_at = ?, attempt_count = 1
            WHERE idempotency_key = ?
            """,
            (now_ts() - 50, scout.build_idempotency_key("test_job", "board_b", "job-expired")),
        )
        conn.commit()
        conn.close()

        d2 = CoopDispatcher(db_path=db_path, worker_id="w-2", default_lease_seconds=30)
        reclaimed = d2.claim_task()
        assert reclaimed is not None and reclaimed["payload"]["step"] == 1
        assert d2.complete_task(reclaimed["id"]) is True

        # 3. Fatal error -> DLQ -> replay_dlq
        scout.enqueue_task("test_job", "board_c", "job-fatal", {"bad": True}, max_attempts=3)
        fatal_task = d2.claim_task()
        assert fatal_task is not None
        outcome = d2.fail_task(fatal_task["id"], "invalid_schema", "missing required field", fatal=True)
        assert outcome == "dlq"

        replayed_count = replay_dlq(db_path, limit=5)
        assert replayed_count == 1

        time.sleep(0.05)
        print("ALL COOP FLOW TESTS PASSED")


if __name__ == "__main__":
    run_tests()


def _run_extended_profit_and_dlq_checks() -> None:
    from pathlib import Path
    import sqlite3
    import subprocess
    import tempfile
    from coop_scout import CoopScout, score_opportunity

    scored = score_opportunity({"est_payout": 20.0, "est_cost": 2.0}, base_score=0.6)
    assert scored["est_net"] == 18.0, f"Unexpected est_net: {scored}"
    assert scored["priority"] == 80.0, f"Unexpected priority: {scored}"

    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = str(Path(tmpdir) / "extended_test.sqlite3")
        master_py = str(Path(__file__).resolve().parent / "COOP_MASTER.py")

        subprocess.run(
            ["python3", master_py, "--db", db_file, "init"],
            check=True,
            stdout=subprocess.DEVNULL,
        )

        scout = CoopScout(db_file, min_score=0.5)
        scout.enqueue_task(
            "http",
            "smoke",
            "force-404-dlq",
            {"method": "GET", "url": "https://httpbin.org/status/404", "timeout_sec": 5},
        )

        subprocess.run(
            ["python3", master_py, "--db", db_file, "run", "--max-cycles", "5"],
            check=True,
            stdout=subprocess.DEVNULL,
        )

        conn = sqlite3.connect(db_file, timeout=10.0)
        dlq_count = conn.execute("SELECT COUNT(*) FROM tasks_dlq").fetchone()[0]
        conn.close()
        assert dlq_count >= 1, f"Expected DLQ entry after 404, got {dlq_count}"

        subprocess.run(
            ["python3", master_py, "--db", db_file, "replay-dlq", "--limit", "5"],
            check=True,
            stdout=subprocess.DEVNULL,
        )


if __name__ == "__main__":
    _run_extended_profit_and_dlq_checks()
    print("EXTENDED COOP FLOW CHECKS PASSED")
