import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

sample_places = [
    ("Local Taco & Grill Spot", "restaurant", 0, "Dallas", "TX", "Downtown / Oak Cliff", 32.7767, -96.7970, "tacos,casual,local"),
    ("Neighborhood Lounge & Bar", "bar", 0, "Arlington", "TX", "Entertainment / Main Corridor", 32.7357, -97.1081, "drinks,live_music,nightlife"),
    ("Late Night Dance Club", "club", 0, "Dallas", "TX", "Design / Deep Ellum Area", 32.7845, -96.7836, "club,music,late_night"),
    ("Community Park Free Screenings", "free_theater", 1, "Dallas", "TX", "Klyde Warren / Park Lawn", 32.7895, -96.8017, "free,outdoor_theater,couples"),
    ("Sunset Overlook & Walk Trail", "couples_free", 1, "Arlington", "TX", "Lake / Park Trail", 32.6950, -97.1150, "free,couples,sunset,walk"),
]

for p in sample_places:
    exists = conn.execute(
        "SELECT id FROM places WHERE name = ? AND city = ? AND state = ?",
        (p[0], p[3], p[4]),
    ).fetchone()
    if not exists:
        conn.execute(
            """
            INSERT INTO places (name, category, is_free_couples, city, state, address, lat, lon, vibe_tags, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*p, now),
        )

app_exists = conn.execute(
    "SELECT id FROM member_applications WHERE applicant_name = ?",
    ("Steven Cooper",),
).fetchone()
if not app_exists:
    conn.execute(
        """
        INSERT INTO member_applications (applicant_name, city, state, preferred_rail, status, notes, created_at)
        VALUES (?, ?, ?, ?, 'approved', 'Founder / local discovery & check-in tester', ?)
        """,
        ("Steven Cooper", "Dallas", "TX", "cash_app", now),
    )

place_row = conn.execute("SELECT id, lat, lon FROM places LIMIT 1").fetchone()
if place_row:
    checkin_exists = conn.execute(
        "SELECT id FROM place_checkins WHERE place_id = ? AND member_name = ?",
        (place_row["id"], "Steven Cooper"),
    ).fetchone()
    if not checkin_exists:
        conn.execute(
            """
            INSERT INTO place_checkins (place_id, member_name, lat, lon, photo_ref, caption, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                place_row["id"],
                "Steven Cooper",
                place_row["lat"],
                place_row["lon"],
                "photos/sample_checkin.jpg",
                "Testing local spot photo & GPS check-in flow",
                now,
            ),
        )

conn.commit()
print("PLACES:", [dict(r) for r in conn.execute("SELECT id, name, category, is_free_couples, city, state FROM places").fetchall()])
print("APPS:", [dict(r) for r in conn.execute("SELECT id, applicant_name, city, state, preferred_rail, status FROM member_applications").fetchall()])
print("CHECKINS:", [dict(r) for r in conn.execute("SELECT id, place_id, member_name, photo_ref, caption FROM place_checkins").fetchall()])
conn.close()
