import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from database.db import connect as connect_db

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / CONFIG["database"]

def now():
    return datetime.now(timezone.utc).isoformat()

def connect():
    conn = connect_db(db_path=DB)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def request_approval(job_id):
    with connect() as conn:
        job = conn.execute(
            "SELECT status FROM publishing_jobs WHERE id=?",
            (job_id,)
        ).fetchone()

        if not job:
            raise ValueError("Publishing job does not exist")
        if job[0] != "DRAFT":
            raise ValueError("Only draft jobs can request approval")

        conn.execute(
            "INSERT INTO approvals (job_id, decision) VALUES (?, 'PENDING')",
            (job_id,)
        )
        conn.execute(
            "UPDATE publishing_jobs SET status='PENDING_APPROVAL' WHERE id=?",
            (job_id,)
        )
        conn.execute(
            "INSERT INTO audit_log (event, details, created_at) VALUES (?, ?, ?)",
            ("APPROVAL_REQUESTED", f"Job {job_id}", now())
        )

def decide_approval(job_id, decision, confirmation):
    decision = decision.upper()
    if decision not in ("APPROVED", "REJECTED"):
        raise ValueError("Decision must be APPROVED or REJECTED")

    required = f"{decision} COOP JOB {job_id}"
    if confirmation != required:
        raise PermissionError("Exact confirmation required")

    with connect() as conn:
        row = conn.execute(
            """SELECT id FROM approvals
               WHERE job_id=? AND decision='PENDING'
               ORDER BY id DESC LIMIT 1""",
            (job_id,)
        ).fetchone()

        if not row:
            raise ValueError("No pending approval exists")

        conn.execute(
            """UPDATE approvals SET decision=?, approved_at=?
               WHERE id=?""",
            (decision, now() if decision == "APPROVED" else None, row[0])
        )
        conn.execute(
            "UPDATE publishing_jobs SET status=? WHERE id=?",
            (decision, job_id)
        )
        conn.execute(
            "INSERT INTO audit_log (event, details, created_at) VALUES (?, ?, ?)",
            ("APPROVAL_" + decision, f"Job {job_id}", now())
        )
