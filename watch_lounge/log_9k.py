import sqlite3

conn = sqlite3.connect("lounge.db")
cur = conn.cursor()
cur.execute(
    "INSERT INTO messages (room_key, sender, body) VALUES (?, ?, ?)",
    ("title-1", "Steven Cooper", "Milestone target locked at $9,000 across global lounge and creative sessions.")
)
conn.commit()
total = cur.execute("SELECT COUNT(*) FROM messages WHERE room_key = 'title-1'").fetchone()[0]
conn.close()
print("TITLE_1_MSG_COUNT=", total)
