#!/usr/bin/env python3
import json
import sqlite3
from pathlib import Path

DB_PATH = Path.home() / "coop" / "app" / "coop.sqlite3"

def setup_yt_scout_policy():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")

    cur.execute('''
    CREATE TABLE IF NOT EXISTS coop_system_config (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    cur.execute("INSERT OR REPLACE INTO coop_system_config (key, value) VALUES ('youtube_ai_scout_mode', 'ACTIVE');")
    cur.execute("INSERT OR REPLACE INTO coop_system_config (key, value) VALUES ('auto_intake_youtube_gigs', 'ENABLED');")

    cur.execute('''
    INSERT INTO coop_audit_log (task_id, from_state, to_state, triggered_by, notes)
    VALUES (0, 'policy_update', 'yt_scout_configured', 'owner_command', 
            'Enforced YouTube AI Paid Opportunity Scouting & Auto-Intake Pipeline in coop.sqlite3');
    ''')

    conn.commit()
    conn.close()
    print("[+] System Policy Updated: YouTube AI Paid Opportunity Scout is ACTIVE.")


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
    setup_yt_scout_policy()
    ingest_youtube_opportunity(
        title="If I Started AI/ML Freelancing in 2026, I'd Do This",
        url="http://www.youtube.com/watch?v=CRYea6gFWgk",
        channel="Dave Ebbelaar",
        payout_est=2500.0,
        notes="High-ticket AI consulting, Python automation, and anchor client contract workflows"
    )
    ingest_youtube_opportunity(
        title="The AI Career Opportunity Nobody is Talking About in 2026",
        url="http://www.youtube.com/watch?v=iIfOprq2kCM",
        channel="Nate Herk | AI Automation",
        payout_est=1500.0,
        notes="Enterprise AI adoption gap, regulated industry tech, custom automation integration"
    )
