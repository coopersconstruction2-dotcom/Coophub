import shutil
import sqlite3
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
BACKUP_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3.bak_places")

shutil.copy2(DB_PATH, BACKUP_PATH)
conn = sqlite3.connect(DB_PATH)

conn.executescript("""
CREATE TABLE IF NOT EXISTS member_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    applicant_name TEXT NOT NULL,
    city TEXT,
    state TEXT,
    preferred_rail TEXT DEFAULT 'cash_app',
    status TEXT NOT NULL DEFAULT 'pending',
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS places (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    is_free_couples INTEGER NOT NULL DEFAULT 0,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    address TEXT,
    lat REAL,
    lon REAL,
    vibe_tags TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS place_checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    place_id INTEGER NOT NULL REFERENCES places(id),
    member_name TEXT NOT NULL,
    lat REAL,
    lon REAL,
    photo_ref TEXT,
    caption TEXT,
    created_at TEXT NOT NULL
);
""")

conn.commit()
conn.close()
print(f"Backed up to {BACKUP_PATH} and initialized places/checkins/applications tables.")
