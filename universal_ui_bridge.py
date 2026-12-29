import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from coop_operator_v2 import StepCheckpointStore, StepSpec, parse_bounds, run_steps


def xml_to_nodes(xml_path: str | Path = "/sdcard/window_dump.xml") -> list[dict[str, Any]]:
    path = Path(xml_path)
    if not path.exists():
        return []
    try:
        tree = ET.parse(path)
    except (OSError, ET.ParseError):
        return []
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


def sync_xml_to_json(
    xml_path: str | Path = "/sdcard/window_dump.xml",
    json_path: str | Path = "/sdcard/coop_ui_nodes.json",
) -> list[dict[str, Any]]:
    nodes = xml_to_nodes(xml_path)
    if nodes:
        Path(json_path).write_text(json.dumps(nodes), encoding="utf-8")
    return nodes


def load_ui_nodes_universal(
    json_path: str | Path = "/sdcard/coop_ui_nodes.json",
    xml_fallback_path: str | Path = "/sdcard/window_dump.xml",
    max_age_sec: float = 10.0,
) -> list[dict[str, Any]]:
    jpath = Path(json_path)
    xpath = Path(xml_fallback_path)

    if jpath.exists():
        try:
            age = time.time() - jpath.stat().st_mtime
            if age <= max_age_sec:
                data = json.loads(jpath.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return [item for item in data if isinstance(item, dict)]
                if isinstance(data, dict) and isinstance(data.get("nodes"), list):
                    return [item for item in data["nodes"] if isinstance(item, dict)]
        except (OSError, json.JSONDecodeError):
            pass

    if xpath.exists():
        return xml_to_nodes(xpath)

    return []


def run_universal_flow(
    steps: list[StepSpec],
    perform_action: Any,
    db_path: str | Path = "coop_step_checkpoints.db",
    log_path: str | Path = "coop_operator_events.jsonl",
    on_scroll: Any = None,
) -> dict[str, Any]:
    store = StepCheckpointStore(db_path)
    return run_steps(
        steps=steps,
        read_ui_nodes=load_ui_nodes_universal,
        perform_action=perform_action,
        store=store,
        log_path=log_path,
        on_scroll=on_scroll,
    )
