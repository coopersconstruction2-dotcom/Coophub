import json
import os
import sqlite3
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, request

DB_PATH = Path.home() / "coop/state/feedback.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
ADMIN_TOKEN = os.environ.get("COOP_FEEDBACK_TOKEN", "").strip()

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            kind TEXT NOT NULL,
            contact TEXT,
            room_or_service TEXT,
            competitor_ref TEXT,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'new'
        )
    """)
    return conn

def notify_owner(row_dict):
    webhook = os.environ.get("COOP_ALERT_WEBHOOK", "").strip()
    if not webhook:
        return
    payload = json.dumps({
        "text": (
            f"[COOP {row_dict['kind'].upper()}] #{row_dict['id']} "
            f"({row_dict['room_or_service'] or 'general'}): {row_dict['message']}"
        )
    }).encode("utf-8")
    req = urllib.request.Request(
        webhook,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5).read()
    except Exception as exc:
        print(f"Alert webhook failed: {exc}")

@app.post("/api/feedback")
def submit_feedback():
    data = request.get_json(silent=True) or {}
    kind = (data.get("kind") or "idea").strip().lower()
    if kind not in {"complaint", "idea", "outage"}:
        kind = "idea"
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"ok": False, "error": "message is required"}), 400

    record = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "kind": kind,
        "contact": (data.get("contact") or "").strip()[:160],
        "room_or_service": (data.get("room_or_service") or "").strip()[:120],
        "competitor_ref": (data.get("competitor_ref") or "").strip()[:120],
        "message": message[:4000],
    }

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO feedback (created_at, kind, contact, room_or_service, competitor_ref, message)
            VALUES (:created_at, :kind, :contact, :room_or_service, :competitor_ref, :message)
            """,
            record,
        )
        row_id = cur.lastrowid
        conn.commit()

    record["id"] = row_id
    notify_owner(record)
    return jsonify({"ok": True, "id": row_id, "status": "new"}), 201

@app.get("/api/feedback")
def list_feedback():
    if ADMIN_TOKEN:
        supplied = request.headers.get("X-Coop-Token", "").strip()
        if supplied != ADMIN_TOKEN:
            return jsonify({"ok": False, "error": "unauthorized"}), 401
    status = request.args.get("status")
    with get_db() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM feedback WHERE status = ? ORDER BY id DESC LIMIT 100",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM feedback ORDER BY id DESC LIMIT 100"
            ).fetchall()
    return jsonify({"ok": True, "items": [dict(r) for r in rows]})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8791)
