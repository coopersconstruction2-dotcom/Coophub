from pathlib import Path
from typing import Any, Callable

from coop_live_loop import run_task_batch


def run_dispatcher_cycle(
    pending_tasks: list[dict[str, Any]],
    allowed_packages: set[str],
    known_installed: set[str],
    markers_file: str | Path = "screen_markers.json",
    launcher: Callable[[str], object] | None = None,
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
    sleep_on_retry: bool = False,
    log_path: str | Path = "launch_events.jsonl",
    db_path: str | Path = "coop_state.db",
) -> dict[str, Any]:
    """Executes one dispatcher cycle and returns categorized queue buckets."""
    batch = run_task_batch(
        tasks=pending_tasks,
        allowed_packages=allowed_packages,
        known_installed=known_installed,
        markers_file=markers_file,
        launcher=launcher,
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
        sleep_on_retry=sleep_on_retry,
        log_path=log_path,
        db_path=db_path,
    )
    return {
        "processed_count": batch["processed_count"],
        "completed_count": batch["completed_count"],
        "requeue_items": batch["requeue_items"],
        "dead_letter_items": batch["dead_letter_items"],
        "rejected_items": batch["rejected_items"],
        "readiness_ok": batch["readiness_ok"],
        "health_summary": batch["health_summary"],
    }
