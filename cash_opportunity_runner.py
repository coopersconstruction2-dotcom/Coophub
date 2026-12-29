from pathlib import Path
from typing import Any

from coop_operator_v2 import StepSpec
from run_live_flow import run_live_steps


def build_opportunity_flow(
    target_app_label: str,
    query_text: str,
    input_selector: dict[str, Any],
    start_selector: dict[str, Any],
    expected_result_marker: str,
    task_prefix: str = "cash-opp",
    blocked_markers: list[str] | None = None,
) -> list[StepSpec]:
    blockers = blocked_markers or ["Log in", "Sign in", "Verify", "Captcha", "Blocked"]
    return [
        StepSpec(
            task_id=f"{task_prefix}-01",
            step_index=1,
            action="tap",
            selector={"text": target_app_label},
            expected_marker=input_selector.get("text") or input_selector.get("content_desc"),
            blocked_markers=blockers,
        ),
        StepSpec(
            task_id=f"{task_prefix}-02",
            step_index=2,
            action="fill",
            selector=input_selector,
            value=query_text,
            blocked_markers=blockers,
        ),
        StepSpec(
            task_id=f"{task_prefix}-03",
            step_index=3,
            action="tap",
            selector=start_selector,
            expected_marker=expected_result_marker,
            blocked_markers=blockers,
        ),
    ]


def run_opportunity_flow(
    steps: list[StepSpec],
    mode: str = "queue",
    db_path: str | Path = "coop_step_checkpoints.db",
    log_path: str | Path = "coop_operator_events.jsonl",
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
) -> dict[str, Any]:
    return run_live_steps(
        steps=steps,
        db_path=db_path,
        log_path=log_path,
        mode=mode,
        queue_path=queue_path,
    )


if __name__ == "__main__":
    sample_flow = build_opportunity_flow(
        target_app_label="Target App",
        query_text="available tasks",
        input_selector={"resource_id": "com.example.tasks:id/search_input"},
        start_selector={"text": "Find Tasks"},
        expected_result_marker="Open Tasks",
    )
    print("Built steps:", len(sample_flow))
    print(run_opportunity_flow(sample_flow, mode="dry_run"))
