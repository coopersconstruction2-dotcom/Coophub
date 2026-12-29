import json
import sqlite3
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class StepSpec:
    task_id: str
    step_index: int
    action: str  # "fill", "tap", or "wait_marker"
    selector: dict[str, str] = field(default_factory=dict)
    value: str | None = None
    expected_marker: str | None = None
    blocked_markers: list[str] = field(
        default_factory=lambda: [
            "Sign in",
            "Log in",
            "Verify",
            "Verification",
            "CAPTCHA",
            "Two-factor",
            "2FA",
        ]
    )
    scroll_attempts: int = 2
    timeout_sec: float = 3.0
    poll_interval_sec: float = 0.25


class StepCheckpointStore:
    def __init__(self, db_path: str | Path = "coop_step_checkpoints.db") -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS step_checkpoints (
                    task_id TEXT NOT NULL,
                    step_index INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    detail TEXT,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (task_id, step_index)
                )
                """
            )
            conn.commit()

    def is_completed(self, task_id: str, step_index: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT status FROM step_checkpoints WHERE task_id = ? AND step_index = ?",
                (task_id, step_index),
            ).fetchone()
        return bool(row and row[0] == "completed")

    def record(self, task_id: str, step_index: int, action: str, status: str, detail: str) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO step_checkpoints (task_id, step_index, action, status, detail, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id, step_index) DO UPDATE SET
                    action = excluded.action,
                    status = excluded.status,
                    detail = excluded.detail,
                    updated_at = excluded.updated_at
                """,
                (task_id, step_index, action, status, detail, time.time()),
            )
            conn.commit()


def append_event(log_path: str | Path, payload: dict[str, Any]) -> None:
    record = {"ts": time.time(), **payload}
    with Path(log_path).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def parse_bounds(bounds_raw: Any) -> list[int]:
    if isinstance(bounds_raw, list) and len(bounds_raw) >= 4:
        try:
            return [int(bounds_raw[0]), int(bounds_raw[1]), int(bounds_raw[2]), int(bounds_raw[3])]
        except (TypeError, ValueError):
            return []
    if isinstance(bounds_raw, str) and bounds_raw:
        cleaned = bounds_raw.replace("][", ",").replace("[", "").replace("]", "")
        parts = [p.strip() for p in cleaned.split(",") if p.strip()]
        if len(parts) >= 4:
            try:
                return [int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])]
            except ValueError:
                return []
    return []


def dump_ui_nodes_xml(dump_path: str | Path = "/sdcard/window_dump.xml") -> list[dict[str, Any]]:
    path = Path(dump_path)
    subprocess.run(
        ["/system/bin/uiautomator", "dump", str(path)],
        capture_output=True,
        text=True,
        timeout=6.0,
        check=False,
    )
    if not path.exists():
        return []
    tree = ET.parse(path)
    root = tree.getroot()
    nodes: list[dict[str, Any]] = []
    for elem in root.iter("node"):
        rid = elem.attrib.get("resource-id", "")
        txt = elem.attrib.get("text", "")
        desc = elem.attrib.get("content-desc", "")
        bnds = parse_bounds(elem.attrib.get("bounds", ""))
        if rid or txt or desc or bnds:
            nodes.append(
                {
                    "resource_id": rid,
                    "text": txt,
                    "content_desc": desc,
                    "value": txt,
                    "bounds": bnds,
                }
            )
    return nodes


def default_perform_action(action: str, node: dict[str, Any], value: str | None = None) -> None:
    bounds = parse_bounds(node.get("bounds"))
    if len(bounds) < 4:
        raise ValueError(f"Missing valid bounds for action '{action}': {node}")
    cx = (bounds[0] + bounds[2]) // 2
    cy = (bounds[1] + bounds[3]) // 2

    if action == "tap":
        subprocess.run(["input", "tap", str(cx), str(cy)], check=False)
    elif action == "fill":
        subprocess.run(["input", "tap", str(cx), str(cy)], check=False)
        if value is not None:
            escaped = value.replace(" ", "%s")
            subprocess.run(["input", "text", escaped], check=False)


def scroll_screen(direction: str = "down") -> None:
    if direction == "up":
        subprocess.run(["input", "swipe", "500", "450", "500", "1350", "300"], check=False)
    else:
        subprocess.run(["input", "swipe", "500", "1350", "500", "450", "300"], check=False)


def launch_package_and_wait(
    package_name: str,
    ready_marker: str,
    read_ui_nodes: Callable[[], list[dict[str, Any]]],
    timeout_sec: float = 8.0,
    poll_interval_sec: float = 0.5,
) -> dict[str, Any]:
    subprocess.run(
        ["monkey", "-p", package_name, "-c", "android.intent.category.LAUNCHER", "1"],
        capture_output=True,
        text=True,
        check=False,
    )
    deadline = time.monotonic() + timeout_sec
    while True:
        nodes = read_ui_nodes()
        haystack = " ".join(f"{n.get('text') or ''} {n.get('content_desc') or ''}" for n in nodes)
        if ready_marker.lower() in haystack.lower():
            return {"status": "ready", "package": package_name, "marker": ready_marker}
        if time.monotonic() >= deadline:
            return {
                "status": "not_ready",
                "package": package_name,
                "marker": ready_marker,
                "nodes_seen": len(nodes),
            }
        time.sleep(poll_interval_sec)


def find_element(nodes: list[dict[str, Any]], selector: dict[str, str]) -> dict[str, Any] | None:
    for node in nodes:
        if selector.get("resource_id") and node.get("resource_id") == selector["resource_id"]:
            return node
        if selector.get("content_desc") and node.get("content_desc") == selector["content_desc"]:
            return node
        if selector.get("text") and node.get("text") == selector["text"]:
            return node
    return None


def find_blocked_marker(nodes: list[dict[str, Any]], blocked_markers: list[str]) -> str | None:
    haystack = " ".join(f"{n.get('text') or ''} {n.get('content_desc') or ''}" for n in nodes).lower()
    for marker in blocked_markers:
        if marker.lower() in haystack:
            return marker
    return None


def _snapshot_signature(nodes: list[dict[str, Any]]) -> str:
    return json.dumps(
        [
            (
                n.get("resource_id"),
                n.get("content_desc"),
                n.get("text"),
                n.get("value"),
                parse_bounds(n.get("bounds")),
            )
            for n in nodes
        ],
        sort_keys=False,
    )


def execute_step(
    step: StepSpec,
    read_ui_nodes: Callable[[], list[dict[str, Any]]],
    perform_action: Callable[[str, dict[str, Any], str | None], Any],
    store: StepCheckpointStore,
    log_path: str | Path = "coop_operator_events.jsonl",
    on_scroll: Callable[[], None] | None = None,
) -> dict[str, Any]:
    if store.is_completed(step.task_id, step.step_index):
        res = {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "completed",
            "reason": "Already checkpointed",
        }
        append_event(log_path, {"event": "step_result", **res})
        return res

    before_nodes = read_ui_nodes()
    blocked_before = find_blocked_marker(before_nodes, step.blocked_markers)
    if blocked_before is not None:
        reason = f"Blocked by screen marker: {blocked_before}"
        store.record(step.task_id, step.step_index, step.action, "blocked", reason)
        res = {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "blocked",
            "reason": reason,
        }
        append_event(log_path, {"event": "step_result", **res})
        return res

    target = find_element(before_nodes, step.selector) if step.action != "wait_marker" else {}
    scrolls_used = 0
    while target is None and scrolls_used < step.scroll_attempts and on_scroll is not None:
        on_scroll()
        scrolls_used += 1
        time.sleep(step.poll_interval_sec)
        before_nodes = read_ui_nodes()
        target = find_element(before_nodes, step.selector)

    if target is None:
        reason = f"Target element not found after {scrolls_used} scroll(s)"
        store.record(step.task_id, step.step_index, step.action, "retry", reason)
        res = {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "retry",
            "reason": reason,
        }
        append_event(log_path, {"event": "step_result", **res})
        return res

    before_sig = _snapshot_signature(before_nodes)
    if step.action in ("tap", "fill"):
        perform_action(step.action, target, step.value)

    deadline = time.monotonic() + step.timeout_sec
    while True:
        after_nodes = read_ui_nodes()
        blocked_after = find_blocked_marker(after_nodes, step.blocked_markers)
        if blocked_after is not None:
            reason = f"Blocked after action by marker: {blocked_after}"
            store.record(step.task_id, step.step_index, step.action, "blocked", reason)
            res = {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "blocked",
                "reason": reason,
            }
            append_event(log_path, {"event": "step_result", **res})
            return res

        after_sig = _snapshot_signature(after_nodes)
        matched_after = find_element(after_nodes, step.selector) if step.selector else None

        value_verified = (
            step.action == "fill"
            and step.value is not None
            and matched_after is not None
            and (matched_after.get("value") == step.value or matched_after.get("text") == step.value)
        )
        marker_verified = (
            step.expected_marker is not None
            and any(
                step.expected_marker.lower()
                in f"{n.get('text') or ''} {n.get('content_desc') or ''}".lower()
                for n in after_nodes
            )
        )
        screen_changed = after_sig != before_sig

        if value_verified or marker_verified or (step.action == "tap" and screen_changed):
            store.record(step.task_id, step.step_index, step.action, "completed", "Verified state change")
            res = {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "completed",
                "reason": "Verified state change",
            }
            append_event(log_path, {"event": "step_result", **res})
            return res

        if time.monotonic() >= deadline:
            reason = "Post-action change not verified"
            store.record(step.task_id, step.step_index, step.action, "retry", reason)
            res = {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "retry",
                "reason": reason,
            }
            append_event(log_path, {"event": "step_result", **res})
            return res

        time.sleep(step.poll_interval_sec)


def run_steps(
    steps: list[StepSpec],
    read_ui_nodes: Callable[[], list[dict[str, Any]]],
    perform_action: Callable[[str, dict[str, Any], str | None], Any],
    store: StepCheckpointStore,
    log_path: str | Path = "coop_operator_events.jsonl",
    on_scroll: Callable[[], None] | None = None,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for step in sorted(steps, key=lambda s: s.step_index):
        res = execute_step(step, read_ui_nodes, perform_action, store, log_path=log_path, on_scroll=on_scroll)
        results.append(res)
        if res["status"] != "completed":
            return {
                "overall_status": res["status"],
                "stopped_at_step": step.step_index,
                "results": results,
            }
    return {
        "overall_status": "completed",
        "stopped_at_step": None,
        "results": results,
    }


if __name__ == "__main__":
    store = StepCheckpointStore("coop_step_checkpoints.db")
    nodes_state: list[dict[str, Any]] = [
        {
            "resource_id": "com.example.app:id/username",
            "content_desc": "Username",
            "text": "",
            "value": "",
            "bounds": [50, 220, 1030, 340],
        },
        {
            "resource_id": "com.example.app:id/next_btn",
            "content_desc": "Next",
            "text": "Next",
            "value": "",
            "bounds": [50, 400, 1030, 520],
        },
    ]

    def sim_read() -> list[dict[str, Any]]:
        return [dict(n) for n in nodes_state]

    def sim_act(act: str, node: dict[str, Any], val: str | None) -> None:
        if act == "fill":
            for n in nodes_state:
                if n.get("resource_id") == node.get("resource_id"):
                    n["text"] = val or ""
                    n["value"] = val or ""
        elif act == "tap" and node.get("resource_id") == "com.example.app:id/next_btn":
            nodes_state.append(
                {
                    "resource_id": "com.example.app:id/step_two_header",
                    "content_desc": "",
                    "text": "Step 2 Details",
                    "value": "",
                    "bounds": [50, 120, 1030, 220],
                }
            )

    demo_steps = [
        StepSpec(
            task_id="op-v2-demo",
            step_index=1,
            action="fill",
            selector={"resource_id": "com.example.app:id/username"},
            value="coop_worker",
        ),
        StepSpec(
            task_id="op-v2-demo",
            step_index=2,
            action="tap",
            selector={"resource_id": "com.example.app:id/next_btn"},
            expected_marker="Step 2 Details",
        ),
    ]
    print(run_steps(demo_steps, sim_read, sim_act, store))
