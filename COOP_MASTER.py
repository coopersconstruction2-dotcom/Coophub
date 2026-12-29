import argparse
import json
import os
import signal
import sqlite3
import sys
import time
from typing import Any

from coop_dispatcher import CoopDispatcher, now_ts

DEFAULT_DB_PATH = os.environ.get("COOP_DB_PATH", os.path.expanduser("~/coop/coop.sqlite3"))


def init_db(db_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0, isolation_level=None)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA foreign_keys = ON;")

    conn.execute("BEGIN IMMEDIATE;")
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at INTEGER NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idempotency_key TEXT NOT NULL UNIQUE,
                task_type TEXT NOT NULL,
                target_key TEXT,
                payload_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                priority INTEGER NOT NULL DEFAULT 50,
                attempt_count INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                run_after INTEGER NOT NULL DEFAULT 0,
                lease_expires_at INTEGER,
                worker_id TEXT,
                last_error TEXT,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_claim ON tasks(status, run_after, priority DESC, created_at ASC, id ASC);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_lease ON tasks(status, lease_expires_at);"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks_dlq (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL,
                task_type TEXT NOT NULL,
                target_key TEXT,
                payload_json TEXT NOT NULL,
                attempt_count INTEGER NOT NULL,
                error_reason TEXT NOT NULL,
                error_detail TEXT,
                dead_lettered_at INTEGER NOT NULL,
                replayed_at INTEGER
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS target_limits (
                target_key TEXT PRIMARY KEY,
                cooldown_until INTEGER NOT NULL DEFAULT 0,
                consecutive_failures INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                updated_at INTEGER NOT NULL
            );
            """
        )

        row = conn.execute("SELECT version FROM schema_migrations WHERE version = 1").fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (1, ?)",
                (now_ts(),),
            )
        conn.execute("COMMIT;")
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def get_status(db_path: str) -> dict[str, Any]:
    init_db(db_path)
    ts = now_ts()
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        by_status = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM tasks GROUP BY status").fetchall()
        }
        expired_leases = conn.execute(
            """
            SELECT COUNT(*) AS cnt FROM tasks
            WHERE status = 'leased' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?
            """,
            (ts,),
        ).fetchone()["cnt"]
        unreplayed_dlq = conn.execute(
            "SELECT COUNT(*) AS cnt FROM tasks_dlq WHERE replayed_at IS NULL"
        ).fetchone()["cnt"]
        active_cooldowns = conn.execute(
            "SELECT target_key, cooldown_until, consecutive_failures FROM target_limits WHERE cooldown_until > ?",
            (ts,),
        ).fetchall()

        return {
            "db_path": db_path,
            "timestamp": ts,
            "tasks_by_status": by_status,
            "expired_leases": expired_leases,
            "unreplayed_dlq": unreplayed_dlq,
            "active_cooldowns": [dict(r) for r in active_cooldowns],
        }
    finally:
        conn.close()


def replay_dlq(db_path: str, limit: int = 10) -> int:
    init_db(db_path)
    ts = now_ts()
    conn = sqlite3.connect(db_path, timeout=10.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    replayed = 0
    conn.execute("BEGIN IMMEDIATE;")
    try:
        rows = conn.execute(
            """
            SELECT * FROM tasks_dlq
            WHERE replayed_at IS NULL
            ORDER BY id ASC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()

        for dlq_row in rows:
            cur = conn.execute(
                """
                UPDATE tasks
                SET status = 'queued',
                    attempt_count = 0,
                    run_after = ?,
                    lease_expires_at = NULL,
                    worker_id = NULL,
                    last_error = NULL,
                    updated_at = ?
                WHERE id = ?
                """,
                (ts, ts, dlq_row["task_id"]),
            )
            if cur.rowcount == 1:
                conn.execute(
                    "UPDATE tasks_dlq SET replayed_at = ? WHERE id = ?",
                    (ts, dlq_row["id"]),
                )
                replayed += 1

        conn.execute("COMMIT;")
        return replayed
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def handle_noop(payload: dict[str, Any]) -> dict[str, Any]:
    return {"status": "ok", "echo": payload.get("message", "noop_completed")}


def handle_shell(payload: dict[str, Any]) -> dict[str, Any]:
    import subprocess

    cmd = payload.get("cmd")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) for x in cmd):
        raise ValueError("payload.cmd must be a non-empty list of strings")

    timeout_sec = int(payload.get("timeout_sec", 15))
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"command timed out after {timeout_sec}s") from exc

    if proc.returncode != 0:
        stderr_snippet = (proc.stderr or "").strip()[:300]
        raise RuntimeError(f"command exited with {proc.returncode}: {stderr_snippet}")

    return {
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "").strip()[:500],
    }


def handle_http(payload: dict[str, Any]) -> dict[str, Any]:
    import urllib.error
    import urllib.request

    url = payload.get("url")
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        raise ValueError("payload.url must be a valid http:// or https:// URL")

    method = str(payload.get("method") or "GET").upper()
    timeout_sec = float(payload.get("timeout_sec", 15.0))
    headers = payload.get("headers") if isinstance(payload.get("headers"), dict) else {}

    body_bytes = None
    if "body" in payload and payload["body"] is not None:
        if isinstance(payload["body"], (dict, list)):
            body_bytes = json.dumps(payload["body"]).encode("utf-8")
            headers = {"Content-Type": "application/json", **headers}
        else:
            body_bytes = str(payload["body"]).encode("utf-8")

    req = urllib.request.Request(url=url, data=body_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            status = resp.getcode()
            snippet = resp.read(500).decode("utf-8", errors="replace")
            return {"status": status, "body_snippet": snippet}
    except urllib.error.HTTPError as exc:
        detail = exc.read(300).decode("utf-8", errors="replace")
        if 400 <= exc.code < 500:
            raise ValueError(f"HTTP {exc.code} client error: {detail}") from exc
        raise RuntimeError(f"HTTP {exc.code} server error: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"HTTP request transient error: {exc}") from exc


from mailbox_handler import run_mailbox_task  # noqa: E402
from deliverable_handler import handle_deliverable_pack  # noqa: E402


def handle_mailbox_check(payload: dict[str, Any]) -> dict[str, Any]:
    out = run_mailbox_task("mailbox_check", payload)
    if out.get("status") != "completed":
        raise RuntimeError(str(out.get("error") or "mailbox_check_failed"))
    return out["result"]


def handle_gated_external_action(payload: dict[str, Any]) -> dict[str, Any]:
    return run_mailbox_task("mailbox_reply", payload)


TASK_HANDLERS: dict[str, Any] = {
    "noop": handle_noop,
    "deliverable_pack": handle_deliverable_pack,
    "opportunity_execution": handle_noop,
    "shell": handle_shell,
    "http": handle_http,
    "mailbox_check": handle_mailbox_check,
    "mailbox_reply": handle_gated_external_action,
    "external_submit": handle_gated_external_action,
}


def task_handler(task: dict[str, Any]) -> Any:
    payload = task.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("task payload must be a JSON object")

    if payload.get("force_fatal"):
        raise ValueError("forced fatal payload error")
    if payload.get("force_transient"):
        raise RuntimeError("forced transient execution error")

    task_type = str(task.get("task_type") or payload.get("task_type") or "noop")
    handler = TASK_HANDLERS.get(task_type)
    if handler is None:
        raise ValueError(f"unsupported task_type: {task_type}")

    return handler(payload)


def sample_handler(task: dict[str, Any]) -> Any:
    return task_handler(task)


def run_worker_loop(db_path: str, worker_id: str, poll_interval: float = 1.0, max_cycles: int = 0) -> None:
    init_db(db_path)
    dispatcher = CoopDispatcher(db_path=db_path, worker_id=worker_id)
    running = True

    def _handle_signal(_signum: int, _frame: Any) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    cycles = 0
    while running:
        processed = dispatcher.run_once(sample_handler)
        cycles += 1
        if max_cycles > 0 and cycles >= max_cycles:
            break
        if not processed:
            time.sleep(poll_interval)


def main() -> int:
    parser = argparse.ArgumentParser(description="Coop Master Controller")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="Path to SQLite database")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize database schema and migrations")
    sub.add_parser("status", help="Show queue, lease, cooldown, and DLQ status")
    sub.add_parser("healthcheck", help="Run DB integrity and schema health check")

    dlq_cmd = sub.add_parser("replay-dlq", help="Replay unreplayed DLQ tasks back into queue")
    dlq_cmd.add_argument("--limit", type=int, default=10, help="Max DLQ rows to replay")

    worker_cmd = sub.add_parser("run", help="Run dispatcher worker loop")
    worker_cmd.add_argument("--worker-id", default=f"coop-worker-{os.getpid()}")
    worker_cmd.add_argument("--poll-interval", type=float, default=1.0)
    worker_cmd.add_argument("--max-cycles", type=int, default=0)

    args = parser.parse_args()

    if args.command == "init":
        init_db(args.db)
        print(json.dumps({"initialized": True, "db_path": args.db}, indent=2))
        return 0

    if args.command == "status":
        print(json.dumps(get_status(args.db), indent=2))
        return 0

    if args.command == "healthcheck":
        init_db(args.db)
        conn = sqlite3.connect(args.db, timeout=10.0)
        try:
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
                ).fetchall()
            ]
            ok = integrity == "ok" and {"tasks", "tasks_dlq", "target_limits", "schema_migrations"}.issubset(tables)
            print(json.dumps({"healthy": ok, "integrity_check": integrity, "tables": tables}, indent=2))
            return 0 if ok else 1
        finally:
            conn.close()

    if args.command == "replay-dlq":
        count = replay_dlq(args.db, limit=args.limit)
        print(json.dumps({"replayed": count}, indent=2))
        return 0

    if args.command == "run":
        run_worker_loop(
            db_path=args.db,
            worker_id=args.worker_id,
            poll_interval=args.poll_interval,
            max_cycles=args.max_cycles,
        )
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
