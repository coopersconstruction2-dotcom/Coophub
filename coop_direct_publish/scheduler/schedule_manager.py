import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from database.db import connect

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / CONFIG["database"]


def now():
    return datetime.now(timezone.utc)


def schedule_job(job_id, scheduled_at):
    scheduled = datetime.fromisoformat(
        scheduled_at.replace("Z", "+00:00")
    )

    if scheduled.tzinfo is None:
        raise ValueError("Schedule must include a timezone")

    scheduled = scheduled.astimezone(timezone.utc)

    if scheduled <= now():
        raise ValueError("Schedule must be in the future")

    with connect() as conn:
        job = conn.execute(
            "SELECT status FROM publishing_jobs WHERE id=?",
            (job_id,)
        ).fetchone()

        if not job:
            raise ValueError("Job does not exist")

        if job[0] != "APPROVED":
            raise PermissionError("Owner approval required")

        conn.execute(
            "UPDATE publishing_jobs SET scheduled_at=? WHERE id=?",
            (scheduled.isoformat(), job_id)
        )

        conn.execute(
            """INSERT INTO audit_log
            (event, details, created_at) VALUES (?, ?, ?)""",
            (
                "JOB_SCHEDULED",
                f"Job {job_id}: {scheduled.isoformat()}",
                now().isoformat()
            )
        )


def list_due_jobs():
    with connect() as conn:
        return conn.execute(
            """SELECT id, platform, scheduled_at
            FROM publishing_jobs
            WHERE status='APPROVED'
            AND scheduled_at IS NOT NULL
            AND scheduled_at <= ?
            ORDER BY scheduled_at""",
            (now().isoformat(),)
        ).fetchall()


if __name__ == "__main__":
    print("SCHEDULER: READY")
    print("AUTOMATIC PUBLISHING: DISABLED")
    print("DUE JOBS:", len(list_due_jobs()))
