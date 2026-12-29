from pathlib import Path
from typing import Any

from coop_dispatcher_ledger import RecordedDispatch, dispatch_and_persist
from launch_verify import AppSpec
import termux_controller as tc


def process_queued_launch_task(
    task: dict[str, Any],
    controller: tc.LiveTermuxController,
    allowed_packages: set[str],
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
    sleep_on_retry: bool = False,
    log_path: str | Path = "launch_events.jsonl",
    db_path: str | Path = "coop_state.db",
) -> dict[str, Any]:
    """Processes a queued task dict through dispatch_and_persist and returns a loop-ready update."""
    task_id = str(task.get("task_id") or task.get("id") or "task-unknown")
    attempt = int(task.get("attempt", 1))
    idempotency_key = task.get("idempotency_key")

    spec = AppSpec(
        name=str(task.get("spec_name", task.get("name", "Target App"))),
        package_name=str(task["package_name"]),
        ready_markers=tuple(task.get("ready_markers", ("Dashboard",))),
        timeout_sec=float(task.get("timeout_sec", 5.0)),
        poll_interval_sec=float(task.get("poll_interval_sec", 0.25)),
    )

    recorded: RecordedDispatch = dispatch_and_persist(
        task_id=task_id,
        controller=controller,
        spec=spec,
        allowed_packages=allowed_packages,
        attempt=attempt,
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
        sleep_on_retry=sleep_on_retry,
        idempotency_key=str(idempotency_key) if idempotency_key else None,
        log_path=log_path,
        db_path=db_path,
    )

    out = recorded.outcome
    return {
        "task_id": task_id,
        "state": out.directive.outcome,
        "completed": out.completed,
        "requeue": out.requeue,
        "dead_letter": out.dead_letter,
        "rejected": out.rejected,
        "attempt": out.attempt,
        "next_attempt": out.next_attempt,
        "backoff_sec": out.directive.backoff_sec,
        "reason": out.directive.reason,
        "ledger_record": recorded.ledger_record,
    }
