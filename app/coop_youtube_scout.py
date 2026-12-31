#!/usr/bin/env python3
import json
import sqlite3
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"

def setup_yt_scout_policy():
    print("[SAFE MODE] YouTube scout auto-activation is disabled.")
    print("[SAFE MODE] Configuration will not be changed.")

def _is_duplicate_opportunity(conn, url, title):
    cur = conn.cursor()
    if url:
        cur.execute(
            """
            SELECT 1 FROM coop_pipeline_tasks
            WHERE json_extract(payload_json, '$.url') = ?
            LIMIT 1;
            """,
            (url,),
        )
        if cur.fetchone():
            return True
    if title:
        cur.execute(
            """
            SELECT 1 FROM coop_pipeline_tasks
            WHERE json_extract(payload_json, '$.title') = ?
            LIMIT 1;
            """,
            (title,),
        )
        if cur.fetchone():
            return True
    return False

def _already_ingested(conn, url, title):
    cur = conn.cursor()
    if url:
        cur.execute(
            """
            SELECT id FROM coop_pipeline_tasks
            WHERE json_extract(payload_json, '$.url') = ?
            LIMIT 1;
            """,
            (url,),
        )
        if cur.fetchone():
            return True
    if title:
        cur.execute(
            """
            SELECT id FROM coop_pipeline_tasks
            WHERE json_extract(payload_json, '$.title') = ?
            LIMIT 1;
            """,
            (title,),
        )
        if cur.fetchone():
            return True
    return False


def ingest_youtube_opportunity(title, url, channel, payout_est=100.0, notes="Scouted from YouTube AI opportunities"):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")

    if _already_ingested(conn, url, title):
        conn.close()
        print(f'[=] Skipping duplicate YouTube opportunity: {title}')
        return None

    task_uuid = f"YT-OPP-{abs(hash(url)) % 1000000}"
    payload_json = json.dumps({
        "source": "YouTube",
        "title": title,
        "url": url,
        "channel": channel,
        "payout_est_usd": payout_est,
        "notes": notes,
        "qualification": "PAID_ONLY_PASSED"
    })

    cur.execute('''
    INSERT OR REPLACE INTO coop_pipeline_tasks
    (task_uuid, target_name, channel_type, current_state, payload_json, requires_approval)
    VALUES (?, ?, 'youtube_ai_gig', 'staged_for_owner_review', ?, 1);
    ''', (task_uuid, f"{channel} ({title[:30]}...)", payload_json))

    task_id = cur.lastrowid

    cur.execute('''
    INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
    VALUES (?, 'youtube_scout', 'staged_for_owner_review', 'coop_yt_scout', ?);
    ''', (task_id, f"Auto-scouted YouTube AI paid opportunity from channel '{channel}' (${payout_est:.2f} est)"))

    conn.commit()
    conn.close()
    print(f"[+] Ingested YouTube Opportunity: {title} (ID: {task_id})")

if __name__ == "__main__":
    print("[SAFE MODE] YouTube scout startup disabled.")
    print("[SAFE MODE] No opportunities were ingested.")
