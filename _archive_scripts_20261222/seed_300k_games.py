import sqlite3
from pathlib import Path

DB_PATH = Path.home() / "coop" / "game_rooms.sqlite"
TARGET_NEW = 300_000
BATCH_NAME = "batch-300k"
CATEGORIES = ("arcade", "puzzle", "trivia", "strategy", "card", "dice", "casino")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("SELECT COALESCE(MAX(id), 0) FROM games")
start_id = cur.fetchone()[0] + 1

rows = []
for i in range(TARGET_NEW):
    num = start_id + i
    cat = CATEGORIES[i % len(CATEGORIES)]
    slug = f"{BATCH_NAME}-game-{num:07d}"
    title = f"Game {num:07d}"
    file_path = f"incoming_game_batches/{BATCH_NAME}/{cat}/game_{num:07d}.html"
    rows.append((slug, title, cat, BATCH_NAME, file_path))

cur.executemany(
    """
    INSERT OR IGNORE INTO games (slug, title, room_category, source_batch, file_path)
    VALUES (?, ?, ?, ?, ?)
    """,
    rows,
)
conn.commit()

total = cur.execute("SELECT COUNT(*) FROM games").fetchone()[0]
conn.close()
print(f"Target added: {TARGET_NEW} | Total rows in games table: {total}")
