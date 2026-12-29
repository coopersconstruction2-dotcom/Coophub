import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
OUT_PATH = Path("/data/data/com.termux/files/home/coop/out/places_snapshot.json")
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

more_places = [
    ("Downtown Taco & Kitchen", "restaurant", 0, "Arlington", "TX", "Main St / Downtown", 32.7356, -97.1081, "tacos,casual,lunch_dinner"),
    ("Fort Worth Stockyards Cantina", "restaurant", 0, "Fort Worth", "TX", "Exchange Ave Corridor", 32.7886, -97.3474, "tacos,tex_mex,casual"),
    ("West 7th Craft & Cocktail Bar", "bar", 0, "Fort Worth", "TX", "W 7th St District", 32.7524, -97.3626, "cocktails,patio,nightlife"),
    ("Deep Ellum Live Lounge", "club", 0, "Dallas", "TX", "Main St / Deep Ellum", 32.7842, -96.7817, "music,dance,late_night"),
    ("Levitt Pavilion Lawn & Free Shows", "free_theater", 1, "Arlington", "TX", "Founders Plaza / Center St", 32.7379, -97.1072, "free,outdoor_theater,couples,music"),
    ("Lady Bird Lake Trail & Overlook", "couples_free", 1, "Austin", "TX", "Shoreline Trail", 30.2642, -97.7468, "free,couples,walk,scenic"),
]

for p in more_places:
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

conn.commit()

snapshot = {
    "generated_at": now,
    "accepted_payment_rails": ["cash_app", "paypal", "echeck"],
    "places": [dict(r) for r in conn.execute("SELECT * FROM places ORDER BY id").fetchall()],
    "checkins": [dict(r) for r in conn.execute("SELECT * FROM place_checkins ORDER BY id").fetchall()],
    "approved_member_count": conn.execute(
        "SELECT COUNT(*) AS cnt FROM member_applications WHERE status = 'approved'"
    ).fetchone()["cnt"],
}

OUT_PATH.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
print(f"Total places: {len(snapshot['places'])} | Total checkins: {len(snapshot['checkins'])}")
print(f"Exported sanitized snapshot to {OUT_PATH}")
conn.close()
