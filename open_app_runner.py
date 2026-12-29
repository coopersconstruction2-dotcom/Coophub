import argparse
import json
from pathlib import Path
from typing import Any

from coop_bridge_helper import action_to_adb_commands, clear_queue, read_queue
from coop_operator_v2 import StepSpec
from run_live_flow import run_live_steps


def build_open_and_work_flow(
    package_name: str,
    app_label: str,
    query_text: str = "",
    input_selector: dict[str, Any] | None = None,
    start_selector: dict[str, Any] | None = None,
    expected_result_marker: str | None = None,
    task_prefix: str = "app-open",
    blocked_markers: list[str] | None = None,
) -> list[StepSpec]:
    blockers = blocked_markers or ["Log in", "Sign in", "Verify", "Captcha", "Blocked"]
    steps: list[StepSpec] = [
        StepSpec(
            task_id=f"{task_prefix}-01",
            step_index=1,
            action="open_app",
            selector={"package_name": package_name, "text": app_label},
            value=package_name,
            expected_marker=expected_result_marker
            or (input_selector or {}).get("text")
            or (input_selector or {}).get("content_desc"),
            blocked_markers=blockers,
        )
    ]

    step_num = 2
    if input_selector and query_text:
        steps.append(
            StepSpec(
                task_id=f"{task_prefix}-{step_num:02d}",
                step_index=step_num,
                action="fill",
                selector=input_selector,
                value=query_text,
                blocked_markers=blockers,
            )
        )
        step_num += 1

    if start_selector:
        steps.append(
            StepSpec(
                task_id=f"{task_prefix}-{step_num:02d}",
                step_index=step_num,
                action="tap",
                selector=start_selector,
                expected_marker=expected_result_marker,
                blocked_markers=blockers,
            )
        )

    return steps


def run_open_app_flow(
    steps: list[StepSpec],
    mode: str = "queue",
    db_path: str | Path = "coop_step_checkpoints.db",
    log_path: str | Path = "coop_operator_events.jsonl",
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
    clear_first: bool = True,
) -> dict[str, Any]:
    if clear_first and mode == "queue":
        clear_queue(queue_path)
    return run_live_steps(
        steps=steps,
        db_path=db_path,
        log_path=log_path,
        mode=mode,
        queue_path=queue_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Queue app launch and optional opportunity steps")
    parser.add_argument("--package", required=True, help="Android package name, e.g. com.example.app")
    parser.add_argument("--app-label", required=True, help="Human-readable app name")
    parser.add_argument("--query", default="", help="Optional text to fill into input field")
    parser.add_argument("--input-selector", default="", help="Optional JSON selector for input field")
    parser.add_argument("--start-selector", default="", help="Optional JSON selector for start/submit button")
    parser.add_argument("--expected", default="", help="Optional expected marker on target screen")
    parser.add_argument("--mode", default="queue", choices=["queue", "direct", "dry_run"])
    parser.add_argument("--no-clear", action="store_true")
    args = parser.parse_args()

    in_sel = json.loads(args.input_selector) if args.input_selector else None
    st_sel = json.loads(args.start_selector) if args.start_selector else None

    steps = build_open_and_work_flow(
        package_name=args.package,
        app_label=args.app_label,
        query_text=args.query,
        input_selector=in_sel,
        start_selector=st_sel,
        expected_result_marker=args.expected or None,
    )
    summary = run_open_app_flow(steps=steps, mode=args.mode, clear_first=not args.no_clear)
    print("Flow summary:", summary)
    queued = read_queue()
    print("Total queued items:", len(queued))
    for idx, item in enumerate(queued, start=1):
        print(f"  [{idx}] type={item.get('type')} item={item} adb={action_to_adb_commands(item)}")


if __name__ == "__main__":
    main()

def queue_open_app(
    package_name: str,
    app_label: str,
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
    clear_first: bool = True,
) -> dict:
    import json
    import time
    from coop_bridge_helper import clear_queue, read_queue

    qpath = Path(queue_path)
    if clear_first:
        clear_queue(qpath)

    existing = read_queue(qpath) if qpath.exists() else []
    if not isinstance(existing, list):
        existing = []

    action = {
        "timestamp": time.time(),
        "type": "open_app",
        "package": package_name,
        "app_label": app_label,
        "wireless_note": f"disabled_wireless:{package_name} -c android.intent.category.LAUNCHER 1",
    }
    existing.append(action)
    qpath.parent.mkdir(parents=True, exist_ok=True)
    qpath.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return action
