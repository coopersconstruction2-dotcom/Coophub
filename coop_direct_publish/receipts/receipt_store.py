import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from database.db import connect

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / CONFIG["database"]


def now():
    return datetime.now(timezone.utc).isoformat()


def record_api_result(job_id, success, external_post_id=None,
                      post_url=None, details=None):

    if success and not external_post_id:
        raise ValueError("Successful submission requires a post ID")

    with connect() as conn:
        job = conn.execute(
            "SELECT status FROM publishing_jobs WHERE id=?",
            (job_id,)
        ).fetchone()

        if not job:
            raise ValueError("Publishing job does not exist")

        if job[0] != "APPROVED":
            raise PermissionError("Owner approval required")

        status = "SUBMITTED_UNVERIFIED" if success else "FAILED"

        result = json.dumps({
            "status": status,
            "details": details
        })

        cursor = conn.execute(
            """INSERT INTO publishing_receipts
            (job_id, external_post_id, post_url, result, verified_at)
            VALUES (?, ?, ?, ?, NULL)""",
            (job_id, external_post_id, post_url, result)
        )

        conn.execute(
            "UPDATE publishing_jobs SET status=? WHERE id=?",
            (status, job_id)
        )

        conn.execute(
            """INSERT INTO audit_log
            (event, details, created_at) VALUES (?, ?, ?)""",
            ("PUBLICATION_" + status, f"Job {job_id}", now())
        )

        return cursor.lastrowid


def verify_publication(receipt_id, platform_status, confirmed_post_id):
    if platform_status != "PUBLISHED":
        raise ValueError("Platform has not confirmed publication")

    with connect() as conn:
        row = conn.execute(
            """SELECT job_id, external_post_id, result
            FROM publishing_receipts WHERE id=?""",
            (receipt_id,)
        ).fetchone()

        if not row:
            raise ValueError("Receipt does not exist")

        job_id, post_id, result = row

        if not post_id or confirmed_post_id != post_id:
            raise ValueError("Platform post ID does not match")

        data = json.loads(result)

        if data["status"] != "SUBMITTED_UNVERIFIED":
            raise ValueError("Receipt is not awaiting verification")

        data["status"] = "VERIFIED"

        conn.execute(
            """UPDATE publishing_receipts
            SET result=?, verified_at=? WHERE id=?""",
            (json.dumps(data), now(), receipt_id)
        )

        conn.execute(
            "UPDATE publishing_jobs SET status='VERIFIED' WHERE id=?",
            (job_id,)
        )

        conn.execute(
            """INSERT INTO audit_log
            (event, details, created_at) VALUES (?, ?, ?)""",
            ("PUBLICATION_VERIFIED", f"Job {job_id}", now())
        )
