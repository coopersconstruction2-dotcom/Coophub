import argparse
from pathlib import Path

from coop_bridge_helper import action_to_adb_commands, clear_queue, read_queue
from universal_ui_bridge import load_ui_nodes_universal


def clear_stale_mock_files() -> None:
    for p in ["/sdcard/coop_ui_nodes.json", "/sdcard/window_dump.xml"]:
        path = Path(p)
        if path.exists():
            path.unlink()
            print(f"Removed {p}")


def inspect_bridge_state() -> None:
    nodes = load_ui_nodes_universal()
    print(f"UI nodes count: {len(nodes)}")
    for idx, node in enumerate(nodes[:25]):
        if node.get("text") or node.get("content_desc") or node.get("resource_id"):
            print(
                f"  node[{idx}] text={node.get('text')!r} "
                f"desc={node.get('content_desc')!r} "
                f"rid={node.get('resource_id')!r} "
                f"bounds={node.get('bounds')}"
            )

    queued = read_queue()
    print(f"Queued items count: {len(queued)}")
    for idx, item in enumerate(queued[-10:], start=1):
        print(f"  queue[{idx}] type={item.get('type')} cmds={action_to_adb_commands(item)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect or reset Coop UI bridge state")
    parser.add_argument("--reset-mocks", action="store_true", help="Delete stale /sdcard UI dump fixtures")
    parser.add_argument("--clear-queue", action="store_true", help="Clear /sdcard/coop_action_queue.json")
    args = parser.parse_args()

    if args.reset_mocks:
        clear_stale_mock_files()
    if args.clear_queue:
        clear_queue()
    inspect_bridge_state()


if __name__ == "__main__":
    main()
