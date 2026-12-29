from pathlib import Path
from typing import Any

from coop_cli_status import main as status_main
from coop_main_loop_adapter import run_dispatcher_cycle
from live_target_config import create_live_target_setup


def run_live_cycle(
    tasks: list[dict[str, Any]],
    allowed_packages: set[str],
    known_installed: set[str],
    markers_file: str | Path = "screen_markers.json",
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
    sleep_on_retry: bool = False,
) -> dict[str, Any]:
    """Runs a dispatcher cycle using live_target_config helpers and returns queue buckets."""
    # Build live controller and default spec helper to verify live wiring
    if tasks:
        first = tasks[0]
        create_live_target_setup(
            allowed_packages=allowed_packages,
            known_installed=known_installed,
            package_name=str(first["package_name"]),
            spec_name=str(first.get("spec_name", first.get("name", "Live Target App"))),
            ready_markers=tuple(first.get("ready_markers", ("Dashboard",))),
            timeout_sec=float(first.get("timeout_sec", 5.0)),
            poll_interval_sec=float(first.get("poll_interval_sec", 0.25)),
            markers_file=markers_file,
            launcher=None,  # Replace with your real Termux launcher callable when ready
        )

    return run_dispatcher_cycle(
        pending_tasks=tasks,
        allowed_packages=allowed_packages,
        known_installed=known_installed,
        markers_file=markers_file,
        launcher=lambda pkg: None,  # Replace with your real Termux launcher callable when ready
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
        sleep_on_retry=sleep_on_retry,
    )


if __name__ == "__main__":
    status_main(".", "launch_events.jsonl")
