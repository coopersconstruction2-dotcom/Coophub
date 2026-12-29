import time

from coop_bridge_helper import action_to_adb_commands, read_queue
from run_cash_flow import run_configured_cash_flow
from universal_ui_bridge import load_ui_nodes_universal


def wait_for_nodes(poll_interval: float = 1.5, timeout: float = 30.0) -> list[dict]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        nodes = load_ui_nodes_universal()
        if nodes:
            return nodes
        time.sleep(poll_interval)
    return []


def run_once_when_ready(
    target_app_label: str,
    query_text: str,
    input_selector: dict,
    start_selector: dict,
    expected_result_marker: str,
    timeout: float = 30.0,
) -> None:
    nodes = wait_for_nodes(timeout=timeout)
    if not nodes:
        print("Timed out waiting for UI nodes in /sdcard/coop_ui_nodes.json or /sdcard/window_dump.xml")
        return

    print(f"Captured {len(nodes)} UI nodes.")
    for idx, n in enumerate(nodes[:20]):
        if n.get("text") or n.get("content_desc") or n.get("resource_id"):
            print(
                f"  [{idx}] text={n.get('text')!r} desc={n.get('content_desc')!r} "
                f"rid={n.get('resource_id')!r} bounds={n.get('bounds')}"
            )

    summary = run_configured_cash_flow(
        target_app_label=target_app_label,
        query_text=query_text,
        input_selector=input_selector,
        start_selector=start_selector,
        expected_result_marker=expected_result_marker,
        mode="queue",
        clear_first=True,
    )
    print("Flow summary:", summary)
    queued = read_queue()
    print("Queued actions:", len(queued))
    for i, item in enumerate(queued, start=1):
        print(f"  action[{i}] type={item.get('type')} cmds={action_to_adb_commands(item)}")


if __name__ == "__main__":
    run_once_when_ready(
        target_app_label="Target App",
        query_text="available tasks",
        input_selector={"resource_id": "com.example.tasks:id/search_input"},
        start_selector={"text": "Find Tasks"},
        expected_result_marker="Open Tasks",
        timeout=5.0,
    )
