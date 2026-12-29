from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ReadinessReport:
    ok: bool
    checks: dict[str, bool]
    notes: list[str]

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


def evaluate_workspace_readiness(base_dir: str | Path = ".") -> ReadinessReport:
    """Checks core Coop modules and runtime artifacts for baseline readiness."""
    root = Path(base_dir)
    required_files = [
        "launch_verify.py",
        "termux_controller.py",
        "run_launch_step.py",
        "coop_launch_hook.py",
        "coop_dispatcher_bridge.py",
    ]
    checks: dict[str, bool] = {}
    notes: list[str] = []

    for fname in required_files:
        exists = (root / fname).is_file()
        checks[f"file:{fname}"] = exists
        if not exists:
            notes.append(f"Missing expected module: {fname}")

    markers_file = root / "screen_markers.json"
    checks["artifact:screen_markers.json"] = markers_file.is_file()
    if not markers_file.is_file():
        notes.append("screen_markers.json not present yet (optional until file-backed markers are used)")

    events_file = root / "launch_events.jsonl"
    checks["artifact:launch_events.jsonl"] = events_file.is_file()
    if not events_file.is_file():
        notes.append("launch_events.jsonl not present yet (created on first logged event)")

    ok = all(checks[f"file:{name}"] for name in required_files)
    return ReadinessReport(ok=ok, checks=checks, notes=notes)


def summarize_jsonl_events(log_path: str | Path = "launch_events.jsonl") -> dict[str, Any]:
    """Summarizes outcomes and retry counts from launch_events.jsonl for observability."""
    p = Path(log_path)
    if not p.exists():
        return {"total_events": 0, "by_action": {}, "by_status": {}}

    by_action: dict[str, int] = {}
    by_status: dict[str, int] = {}
    total = 0

    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        total += 1
        act = str(row.get("action", "unknown"))
        st = str(row.get("status", "unknown"))
        by_action[act] = by_action.get(act, 0) + 1
        by_status[st] = by_status.get(st, 0) + 1

    return {
        "total_events": total,
        "by_action": by_action,
        "by_status": by_status,
    }
