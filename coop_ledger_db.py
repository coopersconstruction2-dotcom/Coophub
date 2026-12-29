from pathlib import Path
import sqlite3
import time
from typing import Any

from coop_dispatcher_bridge import DispatchOutcome


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS task_dispatch_state (
    idempotency_key TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    package_name TEXT NOT NULL,
    spec_name TEXT NOT NULL,
    state TEXT NOT NULL,
    attempt INTEGER NOT NULL,
    next_attempt INTEGER,
    backoff_sec REAL NOT NULL DEFAULT 0.0,
    next_eligible_at REAL NOT NULL DEFAULT 0.0,
    last_reason TEXT NOT NULL DEFAULT '',
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS task_dispatch_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    idempotency_key TEXT NOT NULL,
    task_id TEXT NOT NULL,
    outcome TEXT NOT NULL,
    attempt INTEGER NOT NULL,
    backoff_sec REAL NOT NULL DEFAULT 0.0,
    reason TEXT NOT NULL DEFAULT '',
    recorded_at REAL NOT NULL
);
"""


class CoopLedgerDB:
    """SQLite-backed idempotency and state store for Coop launch dispatch outcomes."""

    def __init__(self, db_path: str | Path = "coop_state.db") -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def record_outcome(
        self,
        task_id: str,
        outcome: DispatchOutcome,
        idempotency_key: str | None = None,
        now_monotonic: float | None = None,
    ) -> dict[str, Any]:
        """Atomically upserts task state and appends an immutable transition row."""
        now = time.monotonic() if now_monotonic is None else now_monotonic
        key = idempotency_key or f"{task_id}:{outcome.directive.package_name}:{outcome.directive.spec_name}"
        state = outcome.directive.outcome
        backoff = float(outcome.directive.backoff_sec)
        next_eligible = (now + backoff) if outcome.requeue else now
        reason = str(outcome.directive.reason)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO task_dispatch_state (
                    idempotency_key, task_id, package_name, spec_name, state,
                    attempt, next_attempt, backoff_sec, next_eligible_at,
                    last_reason, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(idempotency_key) DO UPDATE SET
                    state = excluded.state,
                    attempt = excluded.attempt,
                    next_attempt = excluded.next_attempt,
                    backoff_sec = excluded.backoff_sec,
                    next_eligible_at = excluded.next_eligible_at,
                    last_reason = excluded.last_reason,
                    updated_at = excluded.updated_at
                """,
                (
                    key,
                    task_id,
                    outcome.directive.package_name,
                    outcome.directive.spec_name,
                    state,
                    outcome.attempt,
                    outcome.next_attempt,
                    backoff,
                    next_eligible,
                    reason,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO task_dispatch_history (
                    idempotency_key, task_id, outcome, attempt, backoff_sec, reason, recorded_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (key, task_id, state, outcome.attempt, backoff, reason, now),
            )

        return {
            "idempotency_key": key,
            "task_id": task_id,
            "state": state,
            "attempt": outcome.attempt,
            "next_attempt": outcome.next_attempt,
            "backoff_sec": backoff,
            "next_eligible_at": round(next_eligible, 4),
        }

    def get_state(self, idempotency_key: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM task_dispatch_state WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        return dict(row) if row else None
