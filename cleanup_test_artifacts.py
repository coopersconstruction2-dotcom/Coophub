import json
from pathlib import Path

from coop_cli_status import main as status_main


def main() -> None:
    root = Path(".")
    test_script = root / "test_non_happy_paths.py"
    if test_script.exists():
        test_script.unlink()
        print("Removed test_non_happy_paths.py")

    markers_path = root / "screen_markers.json"
    markers_path.write_text(json.dumps({"markers": []}, indent=2) + "\n", encoding="utf-8")
    print("Reset screen_markers.json")

    status_main(str(root), "launch_events.jsonl")


if __name__ == "__main__":
    main()
