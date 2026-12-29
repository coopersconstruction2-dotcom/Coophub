import json, shutil, sqlite3

db_path = "lounge.db"
shutil.copy2(db_path, "lounge.db.bak")

conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS titles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT DEFAULT 'Featured',
    duration_label TEXT DEFAULT '10 min',
    video_url TEXT NOT NULL,
    tagline TEXT DEFAULT '',
    creator_split_pct INTEGER DEFAULT 50,
    regions_label TEXT DEFAULT 'Global',
    subtitles_json TEXT DEFAULT '[]'
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room TEXT NOT NULL,
    sender TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

extra_titles = [
    (
        "Neon Pulse: 4K Showcase",
        "Sci-Fi / 4K Demo",
        "8 min",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerFun.mp4",
        "High-energy night showcase built for multi-language watch rooms.",
        60,
        "Global • 4K/1080p",
        json.dumps([
            {"lang": "en", "label": "English (.vtt)", "src": "/subtitles/sample-en.vtt"},
            {"lang": "es", "label": "Español (CC)", "src": ""},
            {"lang": "ar", "label": "العربية (RTL)", "src": ""}
        ]),
    ),
    (
        "Backstage Studio Sessions",
        "Music & Culture",
        "12 min",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerJoy.mp4",
        "Studio sessions, late-night mixes, and live creator commentary.",
        65,
        "North America • 1080p",
        json.dumps([
            {"lang": "en", "label": "English (.vtt)", "src": "/subtitles/sample-en.vtt"},
            {"lang": "fr", "label": "Français", "src": ""}
        ]),
    ),
    (
        "Midnight Dispatch",
        "Action / Thriller",
        "14 min",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerMeltdowns.mp4",
        "Fast-paced cut with live room chat and regional split tracking.",
        55,
        "Global • 1080p/720p",
        json.dumps([
            {"lang": "en", "label": "English (.vtt)", "src": "/subtitles/sample-en.vtt"},
            {"lang": "pt", "label": "Português", "src": ""}
        ]),
    ),
    (
        "Horizon Builders",
        "Documentary",
        "16 min",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4",
        "Independent creators, long-haul runs, and hands-on builds.",
        50,
        "Global • 1080p",
        json.dumps([
            {"lang": "en", "label": "English (.vtt)", "src": "/subtitles/sample-en.vtt"},
            {"lang": "ja", "label": "日本語", "src": ""}
        ]),
    ),
]

existing = {row[0] for row in cur.execute("SELECT title FROM titles").fetchall()}
for item in extra_titles:
    if item[0] not in existing:
        cur.execute(
            """
            INSERT INTO titles (
                title, category, duration_label, video_url, tagline,
                creator_split_pct, regions_label, subtitles_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            item,
        )

seed_rooms = [
    ("global-lounge", "Steven Cooper", "Live Lounge is open — switch rooms or titles anytime."),
    ("CoopVideo-834973", "Steven Cooper", "CoopVideo-834973 room synced with Watch Lounge."),
    ("studio-sessions", "Steven Cooper", "Music & studio room active."),
]
existing_msgs = cur.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
if existing_msgs == 0:
    cur.executemany(
        "INSERT INTO chat_messages (room, sender, body) VALUES (?, ?, ?)",
        seed_rooms,
    )

conn.commit()
print("Total titles:", cur.execute("SELECT COUNT(*) FROM titles").fetchone()[0])
print("Total chat messages:", cur.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
conn.close()
