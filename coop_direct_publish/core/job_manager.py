import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from database.db import connect

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / CONFIG["database"]

PLATFORMS = set(CONFIG["platforms"])

def now():
    return datetime.now(timezone.utc).isoformat()

def create_draft(platform, content, media_path=None):
    platform = platform.lower().strip()

    if platform not in PLATFORMS:
        raise ValueError("Unsupported platform")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Content cannot be empty")

    if media_path:
        media = (ROOT / "media" / media_path).resolve()
        if not media.is_relative_to((ROOT / "media").resolve()):
            raise ValueError("Invalid media path")
        if not media.is_file():
            raise ValueError("Media file does not exist")
        stored_media = str(media.relative_to(ROOT))
    else:
        stored_media = None

    with connect() as conn:
        cursor = conn.execute(
            """INSERT INTO publishing_jobs
            (platform, content_text, media_path, status, created_at)
            VALUES (?, ?, ?, 'DRAFT', ?)""",
            (platform, content.strip(), stored_media, now())
        )
        job_id = cursor.lastrowid

        conn.execute(
            """INSERT INTO audit_log (event, details, created_at)
            VALUES (?, ?, ?)""",
            ("DRAFT_CREATED", f"Job {job_id}: {platform}", now())
        )

    return job_id

def list_drafts():
    with connect() as conn:
        return conn.execute(
            """SELECT id, platform, status, created_at
            FROM publishing_jobs ORDER BY id DESC"""
        ).fetchall()
