import json
import os
import sqlite3
import time
from datetime import datetime, timezone

DB_PATH = os.path.expanduser("~/coop/data/coop.db")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def _execute_with_retry(fn, retries: int = 5):
    for attempt in range(retries):
        try:
            return fn()
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and attempt < retries - 1:
                time.sleep(0.1 * (attempt + 1))
                continue
            raise


def init_db() -> None:
    def _op():
        with get_conn() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                action_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                risk_tier TEXT NOT NULL DEFAULT 'cautious',
                status TEXT NOT NULL DEFAULT 'queued',
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                last_error TEXT,
                result_json TEXT,
                started_at TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS action_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                event TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL
            );
            """)
    _execute_with_retry(_op)


def log_event(task_id: int | None, event: str, detail: str = "") -> None:
    def _op():
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO action_logs (task_id, event, detail, created_at) VALUES (?, ?, ?, ?)",
                (task_id, event, detail[:1000], utc_now()),
            )
            conn.commit()
    _execute_with_retry(_op)


def enqueue_task(title: str, action_type: str, payload: dict, risk_tier: str = "cautious") -> int:
    now = utc_now()
    def _op():
        with get_conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO tasks (title, action_type, payload_json, risk_tier, status, updated_at)
                VALUES (?, ?, ?, ?, 'queued', ?)
                """,
                (title, action_type, json.dumps(payload), risk_tier, now),
            )
            conn.commit()
            return cur.lastrowid
    task_id = _execute_with_retry(_op)
    log_event(task_id, "queued", f"{action_type} ({risk_tier})")
    return task_id


def recover_stuck_tasks(timeout_seconds: int = 120) -> None:
    def _op():
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, started_at, attempts, max_attempts FROM tasks WHERE status = 'running'"
            ).fetchall()
            now_ts = time.time()
            timed_out = []
            for row in rows:
                if not row["started_at"]:
                    continue
                started_ts = datetime.fromisoformat(row["started_at"]).timestamp()
                if now_ts - started_ts > timeout_seconds:
                    next_status = "dead_letter" if row["attempts"] >= row["max_attempts"] else "queued"
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = ?, last_error = 'Watchdog timeout exceeded', updated_at = ?
                        WHERE id = ?
                        """,
                        (next_status, utc_now(), row["id"]),
                    )
                    timed_out.append((row["id"], next_status))
            conn.commit()
            return timed_out

    for task_id, next_status in _execute_with_retry(_op):
        log_event(task_id, "watchdog_timeout", f"Moved to {next_status}")


def mark_outcome(task_id: int, outcome: str, detail: str = "", result: dict | None = None) -> None:
    now = utc_now()
    retry_sleep = 0.0
    log_tuple = None

    def _op():
        nonlocal retry_sleep, log_tuple
        with get_conn() as conn:
            row = conn.execute(
                "SELECT attempts, max_attempts FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
            attempts = (row["attempts"] if row else 0) + 1
            max_attempts = row["max_attempts"] if row else 3

            if outcome == "completed":
                conn.execute(
                    "UPDATE tasks SET status = 'completed', attempts = ?, result_json = ?, updated_at = ? WHERE id = ?",
                    (attempts, json.dumps(result or {}), now, task_id),
                )
                log_tuple = ("completed", detail)
            elif outcome == "needs_review":
                conn.execute(
                    "UPDATE tasks SET status = 'needs_review', attempts = ?, last_error = ?, updated_at = ? WHERE id = ?",
                    (attempts, detail, now, task_id),
                )
                log_tuple = ("needs_review", detail)
            else:
                if attempts < max_attempts:
                    retry_sleep = float(min(60, 2 ** attempts))
                    conn.execute(
                        "UPDATE tasks SET status = 'queued', attempts = ?, last_error = ?, updated_at = ? WHERE id = ?",
                        (attempts, detail, now, task_id),
                    )
                    log_tuple = ("retry_queued", f"Attempt {attempts}/{max_attempts}: {detail}")
                else:
                    conn.execute(
                        "UPDATE tasks SET status = 'dead_letter', attempts = ?, last_error = ?, updated_at = ? WHERE id = ?",
                        (attempts, detail, now, task_id),
                    )
                    log_tuple = ("dead_letter", detail)
            conn.commit()

    _execute_with_retry(_op)
    if retry_sleep > 0:
        time.sleep(retry_sleep)
    if log_tuple:
        log_event(task_id, log_tuple[0], log_tuple[1])
