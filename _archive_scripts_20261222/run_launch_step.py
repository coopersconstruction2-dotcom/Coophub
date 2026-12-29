from pathlib import Path
from typing import Any

from launch_verify import AppSpec, LaunchResult, launch_and_verify
import termux_controller as tc


def run_launch_step(
    controller: tc.LiveTermuxController,
    spec: AppSpec,
    allowed_packages: set[str],
    log_path: str | Path = "launch_events.jsonl",
) -> dict[str, Any]:
    """Executes launch verification, routes the result, logs it, and returns dispatch metadata."""
    result: LaunchResult = launch_and_verify(controller, spec, allowed_packages)
    routed: dict[str, Any] = tc.route_launch_result(result)
    logged_to: Path = tc.append_routed_event(routed, log_path=log_path)

    return {
        **routed,
        "spec_name": spec.name,
        "log_path": str(logged_to),
        "should_complete": routed["action"] == "complete",
        "should_retry": bool(routed["retryable"]),
        "needs_dead_letter": routed["action"] == "dead_letter_review",
    }
