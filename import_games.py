import re
import sqlite3
from pathlib import Path

BASE = Path.home() / "coop"
DB_PATH = BASE / "game_rooms.sqlite"

SCAN_DIRS = [
    BASE / "out/games",
    BASE / "incoming_game_batches",
]

GAME_EXTS = {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".py"}

def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "untitled-game"

def infer_category(rel_parts) -> str:
    joined = "/".join(p.lower() for p in rel_parts)
    for cat in ("arcade", "puzzle", "trivia", "strategy", "card", "dice", "casino", "slots", "poker"):
        if cat in joined:
            return cat
    return "uncategorized"

def infer_batch(rel_parts) -> str:
    if len(rel_parts) >= 2 and rel_parts[0] == "incoming_game_batches":
        return rel_parts[1]
    if rel_parts:
        return rel_parts[0]
    return "root"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

inserted = 0
skipped = 0

for root in SCAN_DIRS:
    if not root.exists():
        continue
    for path in sorted(root.rglob("*")):
        if "node_modules" in path.parts or "__pycache__" in path.parts:
            continue
        if not path.is_file() or path.suffix.lower() not in GAME_EXTS:
            continue

        rel_path = str(path.relative_to(BASE))
        rel_parts = path.relative_to(BASE).parts
        stem_clean = re.sub(r"(Game|Engine|Component)$", "", path.stem, flags=re.IGNORECASE) or path.stem
        title = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem_clean).replace("-", " ").replace("_", " ").strip().title()
        batch = infer_batch(rel_parts)
        category = infer_category(rel_parts)
        slug = slugify(f"{batch}-{path.stem}")

        cur.execute(
            """
            INSERT OR IGNORE INTO games (slug, title, room_category, source_batch, file_path)
            VALUES (?, ?, ?, ?, ?)
            """,
            (slug, title, category, batch, rel_path),
        )
        if cur.rowcount > 0:
            inserted += 1
        else:
            skipped += 1

conn.commit()
total = cur.execute("SELECT COUNT(*) FROM games").fetchone()[0]
conn.close()

print(f"Inserted: {inserted} | Already present/skipped: {skipped} | Total in games table: {total}")
