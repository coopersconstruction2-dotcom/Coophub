from coop_main_loop_adapter import run_dispatcher_cycle


def main() -> None:
    allowed_packages = {"com.twitter.android"}
    installed_packages = {"com.twitter.android"}
    pending_tasks = [
        {
            "task_id": "demo-job-01",
            "spec_name": "Target App",
            "package_name": "com.twitter.android",
            "ready_markers": ["Dashboard"],
            "timeout_sec": 8.0,
            "poll_interval_sec": 0.5,
            "attempt": 1,
        }
    ]

    cycle = run_dispatcher_cycle(
        pending_tasks=pending_tasks,
        allowed_packages=allowed_packages,
        known_installed=installed_packages,
        markers_file="screen_markers.json",
        launcher=lambda pkg: __import__("subprocess").run(
            ["am", "start", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", pkg],
            stdout=__import__("subprocess").DEVNULL,
            stderr=__import__("subprocess").DEVNULL,
            check=False,
        ),
        max_retries=2,
        base_backoff_sec=1.0,
        sleep_on_retry=False,
    )

    # Typical loop actions:
    next_pending_tasks = cycle["requeue_items"]
    dead_letters = cycle["dead_letter_items"]
    rejections = cycle["rejected_items"]

    print("Processed:", cycle["processed_count"])
    print("Completed:", cycle["completed_count"])
    print("Requeue count:", len(next_pending_tasks))
    print("Dead letters:", len(dead_letters))
    print("Rejections:", len(rejections))
    print("Readiness OK:", cycle["readiness_ok"])


if __name__ == "__main__":
    main()
