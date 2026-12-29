import json
import sqlite3
import time
from typing import Any, Callable, Optional


def now_ts() -> int:
    return int(time.time())


class CoopDispatcher:
    def __init__(
        self,
        db_path: str,
        worker_id: str,
        default_lease_seconds: int = 120,
        base_backoff_seconds: int = 10,
        max_backoff_seconds: int = 300,
    ) -> None:
        self.db_path = db_path
        self.worker_id = worker_id
        self.default_lease_seconds = default_lease_seconds
        self.base_backoff_seconds = base_backoff_seconds
        self.max_backoff_seconds = max_backoff_seconds

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def is_target_cooling_down(self, conn: sqlite3.Connection, target_key: Optional[str], current_ts: int) -> bool:
        if not target_key:
            return False
        row = conn.execute(
            "SELECT cooldown_until FROM target_limits WHERE target_key = ?",
            (target_key,),
        ).fetchone()
        return bool(row and row["cooldown_until"] > current_ts)

    def claim_task(self, lease_seconds: Optional[int] = None) -> Optional[dict[str, Any]]:
        lease_ttl = lease_seconds if lease_seconds is not None else self.default_lease_seconds
        ts = now_ts()
        expires_at = ts + lease_ttl

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                candidates = conn.execute(
                    """
                    SELECT *
                    FROM tasks
                    WHERE (
                        status = 'queued'
                        OR (status = 'leased' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?)
                    )
                      AND run_after <= ?
                      AND attempt_count < max_attempts
                    ORDER BY priority DESC, created_at ASC, id ASC
                    LIMIT 25
                    """,
                    (ts, ts),
                ).fetchall()

                chosen: Optional[sqlite3.Row] = None
                for row in candidates:
                    if not self.is_target_cooling_down(conn, row["target_key"], ts):
                        chosen = row
                        break

                if chosen is None:
                    conn.execute("COMMIT;")
                    return None

                updated = conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'leased',
                        worker_id = ?,
                        lease_expires_at = ?,
                        attempt_count = attempt_count + 1,
                        updated_at = ?
                    WHERE id = ?
                      AND (
                          status = 'queued'
                          OR (status = 'leased' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?)
                      )
                    RETURNING *
                    """,
                    (self.worker_id, expires_at, ts, chosen["id"], ts),
                ).fetchone()

                conn.execute("COMMIT;")
                if updated is None:
                    return None

                task = dict(updated)
                task["payload"] = json.loads(task["payload_json"])
                return task
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def renew_lease(self, task_id: int, lease_seconds: Optional[int] = None) -> bool:
        lease_ttl = lease_seconds if lease_seconds is not None else self.default_lease_seconds
        ts = now_ts()
        new_expires_at = ts + lease_ttl

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                cur = conn.execute(
                    """
                    UPDATE tasks
                    SET lease_expires_at = ?,
                        updated_at = ?
                    WHERE id = ?
                      AND status = 'leased'
                      AND worker_id = ?
                    """,
                    (new_expires_at, ts, task_id, self.worker_id),
                )
                conn.execute("COMMIT;")
                return cur.rowcount == 1
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def complete_task(self, task_id: int) -> bool:
        ts = now_ts()

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                row = conn.execute(
                    "SELECT target_key FROM tasks WHERE id = ? AND status = 'leased' AND worker_id = ?",
                    (task_id, self.worker_id),
                ).fetchone()
                if row is None:
                    conn.execute("ROLLBACK;")
                    return False

                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'completed',
                        worker_id = NULL,
                        lease_expires_at = NULL,
                        last_error = NULL,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (ts, task_id),
                )

                if row["target_key"]:
                    conn.execute(
                        """
                        INSERT INTO target_limits (target_key, cooldown_until, consecutive_failures, last_error, updated_at)
                        VALUES (?, 0, 0, NULL, ?)
                        ON CONFLICT(target_key) DO UPDATE SET
                            cooldown_until = 0,
                            consecutive_failures = 0,
                            last_error = NULL,
                            updated_at = excluded.updated_at
                        """,
                        (row["target_key"], ts),
                    )

                conn.execute("COMMIT;")
                return True
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def fail_task(
        self,
        task_id: int,
        error_reason: str,
        error_detail: Optional[str] = None,
        fatal: bool = False,
        target_cooldown_seconds: int = 0,
    ) -> str:
        ts = now_ts()
        summary_error = f"{error_reason}: {error_detail}" if error_detail else error_reason

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                row = conn.execute(
                    "SELECT * FROM tasks WHERE id = ?",
                    (task_id,),
                ).fetchone()
                if row is None:
                    conn.execute("ROLLBACK;")
                    return "missing"

                attempts = int(row["attempt_count"])
                max_attempts = int(row["max_attempts"])
                target_key = row["target_key"]

                if target_key:
                    prev = conn.execute(
                        "SELECT consecutive_failures FROM target_limits WHERE target_key = ?",
                        (target_key,),
                    ).fetchone()
                    consec = (int(prev["consecutive_failures"]) if prev else 0) + 1
                    cooldown_until = ts + target_cooldown_seconds if target_cooldown_seconds > 0 else 0
                    conn.execute(
                        """
                        INSERT INTO target_limits (target_key, cooldown_until, consecutive_failures, last_error, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(target_key) DO UPDATE SET
                            cooldown_until = MAX(target_limits.cooldown_until, excluded.cooldown_until),
                            consecutive_failures = excluded.consecutive_failures,
                            last_error = excluded.last_error,
                            updated_at = excluded.updated_at
                        """,
                        (target_key, cooldown_until, consec, summary_error[:1000], ts),
                    )

                if fatal or attempts >= max_attempts:
                    conn.execute(
                        """
                        INSERT INTO tasks_dlq (
                            task_id, idempotency_key, task_type, target_key,
                            payload_json, attempt_count, error_reason, error_detail,
                            dead_lettered_at, replayed_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                        """,
                        (
                            row["id"],
                            row["idempotency_key"],
                            row["task_type"],
                            target_key,
                            row["payload_json"],
                            attempts,
                            error_reason[:255],
                            error_detail,
                            ts,
                        ),
                    )
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = 'dlq',
                            worker_id = NULL,
                            lease_expires_at = NULL,
                            last_error = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (summary_error[:1000], ts, task_id),
                    )
                    conn.execute("COMMIT;")
                    return "dlq"

                backoff = min(
                    self.max_backoff_seconds,
                    self.base_backoff_seconds * (2 ** max(0, attempts - 1)),
                )
                run_after = ts + backoff
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'queued',
                        worker_id = NULL,
                        lease_expires_at = NULL,
                        run_after = ?,
                        last_error = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (run_after, summary_error[:1000], ts, task_id),
                )
                conn.execute("COMMIT;")
                return "queued"
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def run_once(self, handler: Callable[[dict[str, Any]], Any]) -> bool:
        task = self.claim_task()
        if task is None:
            return False

        try:
            handler(task)
            self.complete_task(task["id"])
        except ValueError as exc:
            self.fail_task(
                task["id"],
                error_reason="validation_error",
                error_detail=str(exc),
                fatal=True,
            )
        except Exception as exc:
            self.fail_task(
                task["id"],
                error_reason="execution_error",
                error_detail=str(exc),
                fatal=False,
            )
        return True
