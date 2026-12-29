from pathlib import Path

def main(root: str = ".", events_file: str = "launch_events.jsonl") -> int:
    p = Path(root) / events_file
    if not p.exists():
        print(f"No {events_file} yet")
        return 0
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"Events ({events_file}): {len(lines)}")
    for line in lines[-5:]:
        print(line)
    return 0
