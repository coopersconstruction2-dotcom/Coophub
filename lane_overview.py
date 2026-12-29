import sqlite3

conn = sqlite3.connect("coop.sqlite3")
cur = conn.cursor()

lane_counts = cur.execute("""
    SELECT lane, status, COUNT(*)
    FROM dallas_slots
    WHERE is_test = 0
    GROUP BY lane, status
    ORDER BY lane, status
""").fetchall()

top_scores = cur.execute("""
    SELECT id, room_name, score, deal_option, region_scope, tz_code
    FROM game_room_scores
    WHERE is_test = 0
    ORDER BY score DESC, id DESC
""").fetchall()

print("=== REAL SLOTS BY LANE & STATUS (is_test = 0) ===")
for row in lane_counts:
    print(row)

print("\n=== CURRENT SCOREBOARD (is_test = 0) ===")
for row in top_scores:
    print(row)

conn.close()
