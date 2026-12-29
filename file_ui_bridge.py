import json
from pathlib import Path
from typing import Any


def load_ui_nodes_json(json_path: str | Path = "/sdcard/coop_ui_nodes.json") -> list[dict[str, Any]]:
    path = Path(json_path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict) and isinstance(data.get("nodes"), list):
        return [item for item in data["nodes"] if isinstance(item, dict)]
    return []
