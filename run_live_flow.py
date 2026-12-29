import json
import time
from pathlib import Path
from typing import Any

from coop_operator_v2 import (
    StepCheckpointStore,
    StepSpec,
    default_perform_action,
    run_steps,
    scroll_screen,
)
from universal_ui_bridge import load_ui_nodes_universal


def enqueue_action(
    payload: dict[str, Any],
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
) -> None:
    path = Path(queue_path)
    existing: list[dict[str, Any]] = []
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = [item for item in loaded if isinstance(item, dict)]
        except (OSError, json.JSONDecodeError):
            existing = []
    payload_with_ts = {"timestamp": time.time(), **payload}
    existing.append(payload_with_ts)
    path.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def run_live_steps(
    steps: list[StepSpec],
    db_path: str | Path = "coop_step_checkpoints.db",
    log_path: str | Path = "coop_operator_events.jsonl",
    mode: str = "queue",
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
) -> dict[str, Any]:
    store = StepCheckpointStore(db_path)

    def perform(action: str, node: dict[str, Any], value: str | None) -> None:
        if mode == "dry_run":
            print(f"[DRY_RUN] action={action} node={node} value={value!r}")
            return
        if mode == "queue":
            enqueue_action(
                {
                    "type": "action",
                    "action": action,
                    "node": node,
                    "value": value,
                },
                queue_path=queue_path,
            )
            return
        default_perform_action(action, node, value)

    def on_scroll() -> None:
        if mode == "dry_run":
            print("[DRY_RUN] scroll_screen('down')")
            return
        if mode == "queue":
            enqueue_action(
                {
                    "type": "scroll",
                    "direction": "down",
                },
                queue_path=queue_path,
            )
            return
        scroll_screen("down")

    return run_steps(
        steps=steps,
        read_ui_nodes=load_ui_nodes_universal,
        perform_action=perform,
        store=store,
        log_path=log_path,
        on_scroll=on_scroll,
    )
