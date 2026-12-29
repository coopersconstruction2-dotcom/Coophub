import sqlite3
import sys
from pathlib import Path

COOP_DIR = Path.home() / "coop"
DB_PATH = COOP_DIR / "coop.sqlite3"

sys.path.insert(0, str(COOP_DIR))
from coop_scout import CoopScout, score_opportunity  # noqa: E402


def evaluate_and_accept_job(
    job: dict,
    min_score: float = 0.5,
    coop_share_rate: float = 0.15,
) -> dict:
    est_payout = float(job.get("est_payout", 0.0))
    est_cost = float(job.get("est_cost", 0.0))
    scored = score_opportunity(
        {"est_payout": est_payout, "est_cost": est_cost},
        base_score=float(job.get("base_score", 0.7)),
    )

    if scored["score"] < min_score or (est_payout - est_cost) <= 0:
        return {"accepted": False, "reason": "below_threshold", "scored": scored}

    scout = CoopScout(str(DB_PATH), min_score=min_score)
    enq = scout.enqueue_task(
        job.get("task_type", "http"),
        job.get("source", "inbound_job"),
        job["tag"],
        job["payload"],
    )

    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
    if "coop_share_15" not in cols:
        conn.execute("ALTER TABLE tasks ADD COLUMN coop_share_15 REAL DEFAULT 0.0")

    task_id = conn.execute("SELECT id FROM tasks ORDER BY id DESC LIMIT 1").fetchone()[0]
    expected_share = round(est_payout * coop_share_rate, 2)
    conn.execute(
        """
        UPDATE tasks
        SET priority = ?,
            est_payout = ?,
            est_cost = ?,
            coop_share_15 = ?
        WHERE id = ?
        """,
        (int(scored["priority"]), est_payout, est_cost, expected_share, task_id),
    )
    conn.commit()
    conn.close()

    return {
        "accepted": True,
        "task_id": task_id,
        "expected_coop_share_15": expected_share,
        "enqueue_result": enq,
    }
