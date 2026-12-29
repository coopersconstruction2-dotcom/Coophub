import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
now = datetime.now(timezone.utc).isoformat()

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

conn.executescript(
    """
    CREATE TABLE IF NOT EXISTS food_hubs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        focus TEXT NOT NULL,
        platform_cut_pct REAL NOT NULL DEFAULT 10.0,
        accepted_rails TEXT NOT NULL DEFAULT 'cash_app,paypal,echeck',
        status TEXT NOT NULL DEFAULT 'active',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS creator_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hub_slug TEXT,
        place_id INTEGER,
        creator_name TEXT NOT NULL,
        media_type TEXT NOT NULL DEFAULT 'short_clip',
        media_ref TEXT NOT NULL,
        caption TEXT NOT NULL DEFAULT '',
        is_live INTEGER NOT NULL DEFAULT 0,
        verified_views INTEGER NOT NULL DEFAULT 0,
        reward_status TEXT NOT NULL DEFAULT 'tracking',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS post_comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER NOT NULL,
        author_name TEXT NOT NULL,
        comment_text TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """
)

hubs = [
    ("taco-street-hub", "Taco & Street Kitchen Hub", "Tacos, street food & quick-bite drops", 10.0),
    ("grill-bbq-hub", "Grill, BBQ & Smokehouse Hub", "Grills, BBQ plates, trays & weekend specials", 10.0),
    ("late-night-hub", "Late-Night & Crowd Hub", "Late-night eats, wings, burgers & night crowd", 12.0),
    ("cafe-sweet-sip-hub", "Cafe, Sweet & Sip Hub", "Coffee, desserts, drinks & daytime spots", 10.0),
    ("global-flavor-hub", "Global & Pop-Up Flavor Hub", "Specialty cuisines, pop-ups & global promo", 10.0),
]

for slug, name, focus, cut_pct in hubs:
    exists = conn.execute("SELECT id FROM food_hubs WHERE slug = ?", (slug,)).fetchone()
    if not exists:
        conn.execute(
            """
            INSERT INTO food_hubs (slug, name, focus, platform_cut_pct, accepted_rails, status, created_at)
            VALUES (?, ?, ?, ?, 'cash_app,paypal,echeck', 'active', ?)
            """,
            (slug, name, focus, cut_pct, now),
        )

conn.commit()
print("HUBS:", [dict(r) for r in conn.execute("SELECT id, slug, name, platform_cut_pct, status FROM food_hubs").fetchall()])
print("POSTS_COUNT:", conn.execute("SELECT COUNT(*) AS c FROM creator_posts").fetchone()["c"])
conn.close()
