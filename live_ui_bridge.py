import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

DUMP_PATH = Path("/sdcard/window_dump.xml")


def capture_ui_nodes() -> list[dict[str, Any]]:
    """
    Dumps the live Android screen XML via /system/bin/uiautomator,
    parses nodes, and extracts text, resource-id, content-desc, and bounds.
    """
    try:
        # Run uiautomator dump to capture current screen
        res = subprocess.run(
            ["/system/bin/uiautomator", "dump", str(DUMP_PATH)],
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        if not DUMP_PATH.exists():
            return []

        tree = ET.parse(DUMP_PATH)
        root = tree.getroot()
        nodes: list[dict[str, Any]] = []

        for elem in root.iter("node"):
            resource_id = elem.attrib.get("resource-id", "")
            text = elem.attrib.get("text", "")
            content_desc = elem.attrib.get("content-desc", "")
            bounds_raw = elem.attrib.get("bounds", "")  # Format: "[x1,y1][x2,y2]"

            # Extract center bounds [left, top, right, bottom]
            bounds = []
            if bounds_raw:
                try:
                    parts = bounds_raw.replace("][", ",").replace("[", "").replace("]", "").split(",")
                    bounds = [int(p) for p in parts]
                except ValueError:
                    bounds = []

            if resource_id or text or content_desc:
                nodes.append({
                    "resource_id": resource_id,
                    "text": text,
                    "content_desc": content_desc,
                    "value": text,
                    "bounds": bounds,
                })
        return nodes
    except Exception as e:
        print(f"[Bridge Error] UI dump failed: {e}")
        return []


def perform_live_action(action: str, node: dict[str, Any], value: str | None = None) -> None:
    """
    Executes a physical tap or text entry on the Android target node.
    """
    bounds = node.get("bounds", [])
    if not bounds or len(bounds) < 4:
        print(f"[Bridge Error] Invalid bounds for node: {node}")
        return

    # Calculate center point for click
    center_x = (bounds[0] + bounds[2]) // 2
    center_y = (bounds[1] + bounds[3]) // 2

    if action == "tap":
        print(f"[Live Action] Tapping target at ({center_x}, {center_y})")
        subprocess.run(["input", "tap", str(center_x), str(center_y)])

    elif action == "fill":
        print(f"[Live Action] Focusing target at ({center_x}, {center_y})")
        subprocess.run(["input", "tap", str(center_x), str(center_y)])
        if value:
            # Escape spaces for input text command
            escaped_val = value.replace(" ", "%s")
            print(f"[Live Action] Typing text: '{value}'")
            subprocess.run(["input", "text", escaped_val])


if __name__ == "__main__":
    print("=== Testing Live UI Reader ===")
    nodes = capture_ui_nodes()
    print(f"Captured {len(nodes)} interactive screen nodes.")
    for n in nodes[:5]:
        print("  -", n)
