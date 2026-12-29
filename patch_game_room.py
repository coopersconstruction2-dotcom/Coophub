from pathlib import Path
import shutil
from datetime import datetime

p = Path("scripts/install_game_room_zones.py")
s = p.read_text(encoding="utf-8")

old_write = '    engine_path.write_text(engine_html, encoding="utf-8")'
old_genre = '"genre": genres[i % len(genres)],'
old_url = '&num=${{i}}&speed='

if old_write not in s:
    raise SystemExit("STOP: engine write line not found.")
if s.count(old_genre) != 2:
    raise SystemExit("STOP: genre entries did not match expected count.")
if old_url not in s:
    raise SystemExit("STOP: launch URL not found.")

backup = p.with_name(
    "install_game_room_zones.py.pre_v2_" +
    datetime.now().strftime("%Y%m%d_%H%M%S")
)
shutil.copy2(p, backup)

new_write = '''    template_path = Path(__file__).with_name("game_room_engine_v2.html")
    if not template_path.exists():
        raise FileNotFoundError(f"Missing game engine template: {template_path}")
    engine_html = template_path.read_text(encoding="utf-8")
    engine_path.write_text(engine_html, encoding="utf-8")'''

new_genre = '''"genre": genres[i % len(genres)],
                "mode": ["runner", "target", "memory", "paddle", "maze"][(i - 1) % 5],'''

new_url = '&num=${{i}}&mode=${{encodeURIComponent(["runner", "target", "memory", "paddle", "maze"][(i - 1) % 5])}}&speed='

s = s.replace(old_write, new_write, 1)
s = s.replace(old_genre, new_genre)
s = s.replace(old_url, new_url, 1)

p.write_text(s, encoding="utf-8")
print("PATCH SUCCESS")
print("Backup:", backup)
