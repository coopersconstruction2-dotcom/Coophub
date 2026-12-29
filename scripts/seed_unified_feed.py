import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
now = datetime.now(timezone.utc).isoformat()

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

cols = {r["name"] for r in conn.execute("PRAGMA table_info(creator_posts)").fetchall()}
if "vibe_mode" not in cols:
    conn.execute("ALTER TABLE creator_posts ADD COLUMN vibe_mode TEXT NOT NULL DEFAULT 'all_in_one'")

existing = conn.execute("SELECT COUNT(*) AS c FROM creator_posts").fetchone()["c"]
if existing == 0:
    sample_posts = [
        (
            "taco-street-hub",
            None,
            "Steven Cooper",
            "short_clip",
            "media/taco_drop_clip.mp4",
            "Fresh off the flat-top—local street taco run & live crowd reaction.",
            1,
            0,
            "tracking",
            "short_clip",
        ),
        (
            "grill-bbq-hub",
            None,
            "Dallas Pit Crew",
            "photo_drop",
            "media/smokehouse_tray.jpg",
            "Weekend tray shots and real-time talk on who's pulling up.",
            0,
            0,
            "tracking",
            "visual_spot",
        ),
        (
            "late-night-hub",
            None,
            "Night Pulse",
            "pulse_thread",
            "media/late_night_thread.json",
            "After-midnight spots & live banter—drop your go-to late spot below.",
            0,
            0,
            "tracking",
            "live_pulse",
        ),
    ]
    for p in sample_posts:
        conn.execute(
            """
            INSERT INTO creator_posts (
                hub_slug, place_id, creator_name, media_type, media_ref,
                caption, is_live, verified_views, reward_status, vibe_mode, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*p, now),
        )

    first_post_id = conn.execute("SELECT id FROM creator_posts ORDER BY id ASC LIMIT 1").fetchone()["id"]
    has_comments = conn.execute("SELECT COUNT(*) AS c FROM post_comments").fetchone()["c"]
    if has_comments == 0:
        conn.execute(
            """
            INSERT INTO post_comments (post_id, author_name, comment_text, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (first_post_id, "Local Crew", "This combo of clips, live chat, and spot tags hits different.", now),
        )

conn.commit()
print("POSTS:", [dict(r) for r in conn.execute("SELECT id, hub_slug, creator_name, media_type, vibe_mode, is_live, verified_views, reward_status FROM creator_posts").fetchall()])
print("COMMENTS:", [dict(r) for r in conn.execute("SELECT id, post_id, author_name, comment_text FROM post_comments").fetchall()])
conn.close()
