import argparse
import json
from pathlib import Path

from cash_opportunity_runner import build_opportunity_flow, run_opportunity_flow
from coop_bridge_helper import action_to_adb_commands, clear_queue, read_queue


def run_configured_cash_flow(
    target_app_label: str,
    query_text: str,
    input_selector: dict,
    start_selector: dict,
    expected_result_marker: str,
    mode: str = "queue",
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
    clear_first: bool = True,
) -> dict:
    if clear_first and mode == "queue":
        clear_queue(queue_path)
    steps = build_opportunity_flow(
        target_app_label=target_app_label,
        query_text=query_text,
        input_selector=input_selector,
        start_selector=start_selector,
        expected_result_marker=expected_result_marker,
    )
    return run_opportunity_flow(steps=steps, mode=mode, queue_path=queue_path)


def _parse_selector(raw: str) -> dict:
    loaded = json.loads(raw)
    if not isinstance(loaded, dict):
        raise ValueError("Selector must be a JSON object")
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="Run configured Coop opportunity flow")
    parser.add_argument("--app", required=True, help="Visible text/label of target app or entry button")
    parser.add_argument("--query", required=True, help="Text to fill into the input field")
    parser.add_argument(
        "--input-selector",
        required=True,
        help='JSON selector for input field, e.g. \'{"resource_id": "com.app:id/input"}\'',
    )
    parser.add_argument(
        "--start-selector",
        required=True,
        help='JSON selector for start/submit button, e.g. \'{"text": "Start"}\'',
    )
    parser.add_argument("--expected", required=True, help="Expected marker/text after starting")
    parser.add_argument("--mode", default="queue", choices=["queue", "direct", "dry_run"])
    parser.add_argument("--no-clear", action="store_true", help="Do not clear existing queue first")
    args = parser.parse_args()

    out = run_configured_cash_flow(
        target_app_label=args.app,
        query_text=args.query,
        input_selector=_parse_selector(args.input_selector),
        start_selector=_parse_selector(args.start_selector),
        expected_result_marker=args.expected,
        mode=args.mode,
        clear_first=not args.no_clear,
    )
    print("Flow summary:", out)
    queued = read_queue()
    print("Total queued items:", len(queued))
    for idx, item in enumerate(queued[-5:], start=1):
        print(f"  [{idx}] type={item.get('type')} adb={action_to_adb_commands(item)}")


if __name__ == "__main__":
    main()
