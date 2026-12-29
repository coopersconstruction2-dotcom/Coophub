from dataclasses import dataclass
from pathlib import Path
from typing import Any

from coop_dispatcher_bridge import DispatchOutcome, dispatch_launch_task
from coop_ledger_db import CoopLedgerDB
from launch_verify import AppSpec
import termux_controller as tc


@dataclass(frozen=True)
class RecordedDispatch:
    outcome: DispatchOutcome
    ledger_record: dict[str, Any]


def dispatch_and_persist(
    task_id: str,
    controller: tc.LiveTermuxController,
    spec: AppSpec,
    allowed_packages: set[str],
    attempt: int = 1,
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
    sleep_on_retry: bool = False,
    idempotency_key: str | None = None,
    log_path: str | Path = "launch_events.jsonl",
    db_path: str | Path = "coop_state.db",
) -> RecordedDispatch:
    """Executes launch dispatch, logs the event, and atomically records state in SQLite."""
    outcome = dispatch_launch_task(
        controller=controller,
        spec=spec,
        allowed_packages=allowed_packages,
        attempt=attempt,
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
        sleep_on_retry=sleep_on_retry,
        log_path=str(log_path),
    )
    ledger = CoopLedgerDB(db_path=db_path)
    record = ledger.record_outcome(
        task_id=task_id,
        outcome=outcome,
        idempotency_key=idempotency_key,
    )
    return RecordedDispatch(outcome=outcome, ledger_record=record)
