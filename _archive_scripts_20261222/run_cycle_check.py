from coop_main_loop_adapter import run_dispatcher_cycle


def main() -> None:
    allowed_packages = {"com.example.targetapp"}
    installed_packages = {"com.example.targetapp"}
    pending_tasks = [
        {
            "task_id": "job-cycle-01",
            "spec_name": "Target App",
            "package_name": "com.example.targetapp",
            "ready_markers": ["Dashboard"],
            "timeout_sec": 0.4,
            "poll_interval_sec": 0.1,
            "attempt": 1,
        }
    ]

    cycle = run_dispatcher_cycle(
        pending_tasks=pending_tasks,
        allowed_packages=allowed_packages,
        known_installed=installed_packages,
        markers_file="screen_markers.json",
        launcher=lambda pkg: None,
        max_retries=2,
        base_backoff_sec=1.0,
        sleep_on_retry=False,
    )
    print(
        "Processed:",
        cycle["processed_count"],
        "Completed:",
        cycle["completed_count"],
        "Readiness:",
        cycle["readiness_ok"],
    )


if __name__ == "__main__":
    main()
