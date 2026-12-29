from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LaunchHealthReport:
    total_events: int
    by_action: dict[str, int]
    by_status: dict[str, int]
    avg_elapsed_sec: float
    max_elapsed_sec: float
    dead_letter_count: int
    rejected_count: int
    retry_count: int
    recent_issues: list[dict[str, Any]]

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


def build_launch_health_report(
    log_path: str | Path = "launch_events.jsonl",
    max_issues: int = 5,
) -> LaunchHealthReport:
    p = Path(log_path)
    if not p.exists():
        return LaunchHealthReport(
            total_events=0,
            by_action={},
            by_status={},
            avg_elapsed_sec=0.0,
            max_elapsed_sec=0.0,
            dead_letter_count=0,
            rejected_count=0,
            retry_count=0,
            recent_issues=[],
        )

    by_action: dict[str, int] = {}
    by_status: dict[str, int] = {}
    elapsed_vals: list[float] = []
    issues: list[dict[str, Any]] = []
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
        action = str(row.get("action", "unknown"))
        status = str(row.get("status", "unknown"))
        by_action[action] = by_action.get(action, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1

        elapsed = row.get("elapsed_sec")
        if isinstance(elapsed, (int, float)):
            elapsed_vals.append(float(elapsed))

        if action != "complete":
            issues.append(
                {
                    "action": action,
                    "status": status,
                    "package_name": row.get("package_name"),
                    "detail": row.get("detail", ""),
                }
            )

    avg_elapsed = round(sum(elapsed_vals) / len(elapsed_vals), 4) if elapsed_vals else 0.0
    max_elapsed = round(max(elapsed_vals), 4) if elapsed_vals else 0.0

    return LaunchHealthReport(
        total_events=total,
        by_action=by_action,
        by_status=by_status,
        avg_elapsed_sec=avg_elapsed,
        max_elapsed_sec=max_elapsed,
        dead_letter_count=by_action.get("dead_letter_review", 0),
        rejected_count=by_action.get("rejected", 0),
        retry_count=by_action.get("retry", 0),
        recent_issues=issues[-max_issues:] if max_issues > 0 else [],
    )
