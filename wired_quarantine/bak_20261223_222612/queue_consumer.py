import argparse
import json
from pathlib import Path
from typing import Any

from coop_bridge_helper import action_to_adb_commands, read_queue


def resolve_commands(item: dict[str, Any]) -> list[str]:
    cmds = action_to_adb_commands(item)
    if cmds:
        return list(cmds)
    direct = item.get("adb_command")
    if isinstance(direct, str) and direct.strip():
        return [direct.strip()]
    if item.get("type") == "open_app" and item.get("package"):
        pkg = str(item["package"]).strip()
        return [f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1"]
    return []


def describe_queue(queue_path: str | Path = "/sdcard/coop_action_queue.json") -> list[dict[str, Any]]:
    items = read_queue(queue_path)
    print(f"Pending queue items ({len(items)}):")
    for idx, item in enumerate(items, start=1):
        resolved = resolve_commands(item)
        print(
            f"  [{idx}] type={item.get('type')} package={item.get('package')!r} "
            f"resolved_cmds={resolved}"
        )
    return items


def pop_one(queue_path: str | Path = "/sdcard/coop_action_queue.json") -> dict[str, Any] | None:
    qpath = Path(queue_path)
    items = read_queue(qpath)
    if not items:
        print("Queue is already empty.")
        return None
    head = items.pop(0)
    qpath.write_text(json.dumps(items, indent=2), encoding="utf-8")
    print(f"Popped action type={head.get('type')}; remaining={len(items)}")
    return head


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect or pop items from Coop action queue")
    parser.add_argument("--pop", action="store_true", help="Remove and print the oldest queued item after execution")
    args = parser.parse_args()

    if args.pop:
        pop_one()
    else:
        describe_queue()


if __name__ == "__main__":
    main()
