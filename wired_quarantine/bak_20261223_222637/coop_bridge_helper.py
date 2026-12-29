import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any


def read_queue(queue_path: str | Path = "/sdcard/coop_action_queue.json") -> list[dict[str, Any]]:
    path = Path(queue_path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def clear_queue(queue_path: str | Path = "/sdcard/coop_action_queue.json") -> None:
    path = Path(queue_path)
    path.write_text("[]", encoding="utf-8")


def action_to_adb_commands(item: dict[str, Any]) -> list[str]:
    kind = item.get("type")
    if kind == "scroll":
        direction = item.get("direction", "down")
        if direction == "up":
            return ["input swipe 540 500 540 1600 300"]
        return ["input swipe 540 1600 540 500 300"]

    if kind == "action":
        action = item.get("action")
        node = item.get("node") or {}
        value = item.get("value")
        bounds = node.get("bounds")
        cx, cy = 540, 1000
        if isinstance(bounds, list) and len(bounds) == 4:
            cx = (int(bounds[0]) + int(bounds[2])) // 2
            cy = (int(bounds[1]) + int(bounds[3])) // 2

        if action == "tap":
            return [f"input tap {cx} {cy}"]
        if action == "fill":
            cmds = [f"input tap {cx} {cy}"]
            if value is not None:
                escaped = str(value).replace(" ", "%s")
                cmds.append(f"input text {escaped}")
            return cmds
    return []


def run_queue_shell_commands(
    queue_path: str | Path = "/sdcard/coop_action_queue.json",
    consume: bool = True,
) -> dict[str, Any]:
    items = read_queue(queue_path)
    executed: list[str] = []
    errors: list[str] = []

    for item in items:
        for cmd in action_to_adb_commands(item):
            try:
                proc = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                executed.append(cmd)
                if proc.returncode != 0:
                    errors.append(f"{cmd} -> rc={proc.returncode} stderr={proc.stderr.strip()}")
            except Exception as exc:
                errors.append(f"{cmd} -> {exc}")

    if consume and items:
        archive_dir = Path("queue_archive")
        archive_dir.mkdir(exist_ok=True)
        stamp = int(time.time())
        shutil.copy2(queue_path, archive_dir / f"queue_{stamp}.json")
        clear_queue(queue_path)

    return {
        "queued_items": len(items),
        "executed_commands": executed,
        "errors": errors,
    }
