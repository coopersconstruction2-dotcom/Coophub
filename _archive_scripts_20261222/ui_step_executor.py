import json
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class StepSpec:
    task_id: str
    step_index: int
    action: str  # "fill" or "tap"
    selector: dict[str, str]  # e.g. {"resource_id": "...", "text": "...", "content_desc": "..."}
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
    timeout_sec: float = 2.0
    poll_interval_sec: float = 0.2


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


def find_element(nodes: list[dict[str, Any]], selector: dict[str, str]) -> dict[str, Any] | None:
    """Matches a UI node by resource_id, content_desc, or text."""
    for node in nodes:
        if "resource_id" in selector and node.get("resource_id") == selector["resource_id"]:
            return node
        if "content_desc" in selector and node.get("content_desc") == selector["content_desc"]:
            return node
        if "text" in selector and node.get("text") == selector["text"]:
            return node
    return None


def find_blocked_marker(nodes: list[dict[str, Any]], blocked_markers: list[str]) -> str | None:
    """Returns the first blocking marker (e.g. login/2FA/CAPTCHA) visible on screen."""
    haystack = " ".join(
        f"{n.get('text') or ''} {n.get('content_desc') or ''}" for n in nodes
    ).lower()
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
                n.get("bounds"),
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
) -> dict[str, Any]:
    if store.is_completed(step.task_id, step.step_index):
        return {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "completed",
            "reason": "Already checkpointed",
        }

    before_nodes = read_ui_nodes()
    blocked_before = find_blocked_marker(before_nodes, step.blocked_markers)
    if blocked_before is not None:
        reason = f"Blocked by screen marker: {blocked_before}"
        store.record(step.task_id, step.step_index, step.action, "blocked", reason)
        return {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "blocked",
            "reason": reason,
        }

    before_sig = _snapshot_signature(before_nodes)
    target = find_element(before_nodes, step.selector)

    if target is None:
        store.record(step.task_id, step.step_index, step.action, "retry", "Target element not found")
        return {
            "task_id": step.task_id,
            "step_index": step.step_index,
            "status": "retry",
            "reason": "Target element not found",
        }

    perform_action(step.action, target, step.value)

    deadline = time.monotonic() + step.timeout_sec
    while True:
        after_nodes = read_ui_nodes()
        blocked_after = find_blocked_marker(after_nodes, step.blocked_markers)
        if blocked_after is not None:
            reason = f"Blocked after action by marker: {blocked_after}"
            store.record(step.task_id, step.step_index, step.action, "blocked", reason)
            return {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "blocked",
                "reason": reason,
            }

        after_sig = _snapshot_signature(after_nodes)
        matched_after = find_element(after_nodes, step.selector)

        value_verified = (
            step.action == "fill"
            and step.value is not None
            and matched_after is not None
            and (matched_after.get("value") == step.value or matched_after.get("text") == step.value)
        )
        marker_verified = (
            step.expected_marker is not None
            and any(
                step.expected_marker in (str(n.get("text") or "") + " " + str(n.get("content_desc") or ""))
                for n in after_nodes
            )
        )
        screen_changed = after_sig != before_sig

        if value_verified or marker_verified or (step.action == "tap" and screen_changed):
            store.record(step.task_id, step.step_index, step.action, "completed", "Verified state change")
            return {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "completed",
                "reason": "Verified state change",
            }

        if time.monotonic() >= deadline:
            store.record(step.task_id, step.step_index, step.action, "retry", "Post-action change not verified")
            return {
                "task_id": step.task_id,
                "step_index": step.step_index,
                "status": "retry",
                "reason": "Post-action change not verified",
            }

        time.sleep(step.poll_interval_sec)


def run_steps(
    steps: list[StepSpec],
    read_ui_nodes: Callable[[], list[dict[str, Any]]],
    perform_action: Callable[[str, dict[str, Any], str | None], Any],
    store: StepCheckpointStore,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for step in sorted(steps, key=lambda s: s.step_index):
        res = execute_step(step, read_ui_nodes, perform_action, store)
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
    checkpoint_store = StepCheckpointStore("coop_step_checkpoints.db")
    current_nodes: list[dict[str, Any]] = [
        {
            "resource_id": "com.example.form:id/email_input",
            "content_desc": "Email address",
            "text": "",
            "value": "",
            "bounds": [40, 200, 1040, 320],
        },
        {
            "resource_id": "com.example.form:id/submit_btn",
            "content_desc": "Continue",
            "text": "Continue",
            "value": "",
            "bounds": [40, 360, 1040, 480],
        },
    ]

    def fake_reader() -> list[dict[str, Any]]:
        return [dict(n) for n in current_nodes]

    def fake_actor(action: str, node: dict[str, Any], val: str | None) -> None:
        if action == "fill":
            for n in current_nodes:
                if n.get("resource_id") == node.get("resource_id"):
                    n["value"] = val
                    n["text"] = val
        elif action == "tap" and node.get("resource_id") == "com.example.form:id/submit_btn":
            current_nodes.append(
                {
                    "resource_id": "com.example.form:id/summary_title",
                    "content_desc": "",
                    "text": "Application Summary",
                    "value": "",
                    "bounds": [40, 120, 1040, 220],
                }
            )

    flow = [
        StepSpec(
            task_id="form-demo-02",
            step_index=1,
            action="fill",
            selector={"resource_id": "com.example.form:id/email_input"},
            value="operator@example.com",
        ),
        StepSpec(
            task_id="form-demo-02",
            step_index=2,
            action="tap",
            selector={"resource_id": "com.example.form:id/submit_btn"},
            expected_marker="Application Summary",
        ),
    ]
    print(run_steps(flow, fake_reader, fake_actor, checkpoint_store))
