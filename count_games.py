import json
from pathlib import Path

BASE = Path.home() / "coop"

def load_json_safe(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception as e:
        return {"_error": str(e)}

def extract_names(obj, depth=0):
    found = []
    if depth > 6 or obj is None:
        return found
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, str) and item.strip():
                found.append(item.strip())
            elif isinstance(item, dict):
                for key in ("title", "name", "game", "slug", "id"):
                    val = item.get(key)
                    if isinstance(val, str) and val.strip():
                        found.append(val.strip())
                        break
                else:
                    found.extend(extract_names(item, depth + 1))
            else:
                found.extend(extract_names(item, depth + 1))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in ("games", "game_list", "items", "rooms", "entries") and isinstance(v, (list, dict)):
                found.extend(extract_names(v, depth + 1))
            elif isinstance(v, (list, dict)):
                found.extend(extract_names(v, depth + 1))
    return found

print("=== COOP GAME INVENTORY REPORT ===")
print(f"Base dir: {BASE}\n")

for rel in ["game_rooms.json", "out/partner_games.json"]:
    p = BASE / rel
    data = load_json_safe(p)
    print(f"[JSON] {rel}: ", end="")
    if data is None:
        print("not found")
    elif isinstance(data, dict) and "_error" in data:
        print(f"parse error ({data['_error']})")
    else:
        names = extract_names(data)
        print(f"{len(names)} candidate entries found")
        for n in names[:25]:
            print(f"   - {n}")
        if len(names) > 25:
            print(f"   ... ({len(names) - 25} more)")

print()

scan_roots = [BASE / "out/games", BASE / "incoming_game_batches"]
game_files = []
for root in scan_roots:
    if root.exists():
        for f in sorted(root.rglob("*")):
            if "node_modules" in f.parts:
                continue
            if f.is_file() and f.suffix.lower() in {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".py", ".json"}:
                game_files.append(f)

print(f"[FILES] Found {len(game_files)} non-node_modules code/data files in out/games & incoming_game_batches:")
for f in game_files:
    print(f"   - {f.relative_to(BASE)}")
