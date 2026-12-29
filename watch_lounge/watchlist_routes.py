import sqlite3
from pathlib import Path
from flask import jsonify, request

DB_PATH = Path(__file__).resolve().parent / "lounge.db"

def _connect():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS saved_picks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            viewer_key TEXT NOT NULL,
            title_id INTEGER NOT NULL,
            list_status TEXT NOT NULL DEFAULT 'saved',
            preferred_lang TEXT NOT NULL DEFAULT 'en',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(viewer_key, title_id)
        )
    """)
    return conn

def register_watchlist(app):
    @app.route("/api/watchlist", methods=["GET", "POST"])
    def api_watchlist():
        conn = _connect()
        c = conn.cursor()
        if request.method == "POST":
            d = request.get_json(silent=True) or {}
            viewer = (d.get("viewer_key") or "default").strip()[:64]
            title_id = d.get("title_id")
            action = (d.get("action") or "save").strip()
            lang = (d.get("preferred_lang") or "en").strip()[:16]
            if action == "remove" and title_id is not None:
                c.execute(
                    "DELETE FROM saved_picks WHERE viewer_key=? AND title_id=?",
                    (viewer, int(title_id)),
                )
            elif title_id is not None:
                status_val = (d.get("list_status") or "saved").strip()[:20]
                c.execute(
                    """
                    INSERT INTO saved_picks (viewer_key, title_id, list_status, preferred_lang, updated_at)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(viewer_key, title_id) DO UPDATE SET
                        list_status=excluded.list_status,
                        preferred_lang=excluded.preferred_lang,
                        updated_at=CURRENT_TIMESTAMP
                    """,
                    (viewer, int(title_id), status_val, lang),
                )
            conn.commit()

        viewer = (request.args.get("viewer") or "default").strip()[:64]
        rows = [
            dict(r)
            for r in c.execute(
                """
                SELECT s.*, t.title, t.category, t.duration_label, t.video_url, t.tagline, t.regions_label
                FROM saved_picks s
                JOIN titles t ON t.id = s.title_id
                WHERE s.viewer_key = ?
                ORDER BY s.updated_at DESC
                """,
                (viewer,),
            ).fetchall()
        ]
        conn.close()
        return jsonify({"viewer_key": viewer, "items": rows, "count": len(rows)})
