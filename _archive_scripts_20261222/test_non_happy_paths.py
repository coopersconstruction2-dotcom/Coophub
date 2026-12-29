import json
from coop_health import build_launch_health_report
from coop_ledger_db import CoopLedgerDB
from coop_live_loop import run_task_batch


def write_markers(markers: list[str], path: str = "screen_markers.json") -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"markers": markers}, f)


def main() -> None:
    allowed = {"com.example.targetapp"}
    installed = {"com.example.targetapp", "com.untrusted.app"}

    # 1. Empty markers -> timeout -> retry / requeue_items
    write_markers([])
    batch_retry = run_task_batch(
        tasks=[
            {
                "task_id": "job-retry-01",
                "spec_name": "Target App",
                "package_name": "com.example.targetapp",
                "ready_markers": ["Dashboard"],
                "timeout_sec": 0.25,
                "poll_interval_sec": 0.1,
                "attempt": 1,
            }
        ],
        allowed_packages=allowed,
        known_installed=installed,
        markers_file="screen_markers.json",
        launcher=lambda pkg: None,
        max_retries=2,
        base_backoff_sec=1.0,
        sleep_on_retry=False,
    )
    print("Retry batch -> requeue:", batch_retry["requeue_count"], "items:", batch_retry["requeue_items"])

    # 2. Blocking "Sign in" marker -> interrupted -> dead_letter_items
    write_markers(["Sign in"])
    batch_dl = run_task_batch(
        tasks=[
            {
                "task_id": "job-dl-01",
                "spec_name": "Target App",
                "package_name": "com.example.targetapp",
                "ready_markers": ["Dashboard"],
                "timeout_sec": 0.25,
                "poll_interval_sec": 0.1,
                "attempt": 1,
            }
        ],
        allowed_packages=allowed,
        known_installed=installed,
        markers_file="screen_markers.json",
        launcher=lambda pkg: None,
        max_retries=2,
        base_backoff_sec=1.0,
        sleep_on_retry=False,
    )
    print("Dead-letter batch -> count:", batch_dl["dead_letter_count"], "reason:", batch_dl["dead_letter_items"][0]["step"]["reason"])

    # 3. Disallowed package -> rejected_items
    batch_rej = run_task_batch(
        tasks=[
            {
                "task_id": "job-rej-01",
                "spec_name": "Blocked App",
                "package_name": "com.untrusted.app",
                "ready_markers": ["Dashboard"],
                "timeout_sec": 0.25,
                "poll_interval_sec": 0.1,
                "attempt": 1,
            }
        ],
        allowed_packages=allowed,
        known_installed=installed,
        markers_file="screen_markers.json",
        launcher=lambda pkg: None,
        max_retries=2,
        base_backoff_sec=1.0,
        sleep_on_retry=False,
    )
    print("Rejected batch -> count:", batch_rej["rejected_count"], "reason:", batch_rej["rejected_items"][0]["step"]["reason"])

    # Reset markers file cleanly
    write_markers([])

    db = CoopLedgerDB("coop_state.db")
    print("DB retry state:", db.get_state("job-retry-01:com.example.targetapp:Target App"))
    print("DB auth state:", db.get_state("job-dl-01:com.example.targetapp:Target App"))
    print("DB sec state:", db.get_state("job-rej-01:com.untrusted.app:Blocked App"))
    print("Updated health:", build_launch_health_report().to_json())


if __name__ == "__main__":
    main()
