from pathlib import Path
import time
from typing import Any, Callable

from coop_health import build_launch_health_report
from coop_standards import evaluate_workspace_readiness
from coop_task_runner import process_queued_launch_task
from live_runtime_template import build_app_spec, build_live_controller


def run_task_batch(
    tasks: list[dict[str, Any]],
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
    """Runs a list of task dicts through process_queued_launch_task and returns a batch summary."""
    ctrl = build_live_controller(
        allowed_packages=allowed_packages,
        known_installed=known_installed,
        markers_file=markers_file,
        launcher=launcher,
    )

    results: list[dict[str, Any]] = []
    requeue_items: list[dict[str, Any]] = []
    dead_letter_items: list[dict[str, Any]] = []
    rejected_items: list[dict[str, Any]] = []
    completed_count = 0

    for raw_task in tasks:
        task = dict(raw_task)
        spec = build_app_spec(
            name=str(task.get("spec_name", task.get("name", "Target App"))),
            package_name=str(task["package_name"]),
            ready_markers=tuple(task.get("ready_markers", ("Dashboard",))),
            timeout_sec=float(task.get("timeout_sec", 2.0)),
            poll_interval_sec=float(task.get("poll_interval_sec", 0.1)),
        )
        task.setdefault("spec_name", spec.name)
        task.setdefault("ready_markers", spec.ready_markers)
        task.setdefault("timeout_sec", spec.timeout_sec)
        task.setdefault("poll_interval_sec", spec.poll_interval_sec)

        step = process_queued_launch_task(
            task=task,
            controller=ctrl,
            allowed_packages=allowed_packages,
            max_retries=max_retries,
            base_backoff_sec=base_backoff_sec,
            sleep_on_retry=sleep_on_retry,
            log_path=log_path,
            db_path=db_path,
        )
        results.append(step)

        if step["completed"]:
            completed_count += 1
        elif step["requeue"]:
            next_task = dict(task)
            next_task["attempt"] = step["next_attempt"]
            next_task["backoff_sec"] = step["backoff_sec"]
            requeue_items.append(next_task)
            if sleep_on_retry and step["backoff_sec"] > 0:
                time.sleep(step["backoff_sec"])
        elif step["dead_letter"]:
            dead_letter_items.append({"task": task, "step": step})
        elif step["rejected"]:
            rejected_items.append({"task": task, "step": step})

    readiness = evaluate_workspace_readiness(".")
    health = build_launch_health_report(log_path=log_path)

    return {
        "processed_count": len(results),
        "completed_count": completed_count,
        "requeue_count": len(requeue_items),
        "dead_letter_count": len(dead_letter_items),
        "rejected_count": len(rejected_items),
        "requeue_items": requeue_items,
        "dead_letter_items": dead_letter_items,
        "rejected_items": rejected_items,
        "readiness_ok": readiness.ok,
        "health_summary": {
            "total_events": health.total_events,
            "by_action": health.by_action,
            "avg_elapsed_sec": health.avg_elapsed_sec,
            "max_elapsed_sec": health.max_elapsed_sec,
        },
        "results": results,
    }
