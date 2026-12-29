import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _hash_row(seq, ts_utc, actor, action, entity_id, payload_json, prev_hash) -> str:
    raw = f"{seq}|{ts_utc}|{actor}|{action}|{entity_id}|{payload_json}|{prev_hash}".encode()
    return hashlib.sha256(raw).hexdigest()


def append_event(
    conn: sqlite3.Connection,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict,
):
    ts_utc = datetime.now(timezone.utc).isoformat()
    event_id = str(uuid.uuid4())
    payload_json = _canon(payload)
    with conn:
        row = conn.execute(
            "SELECT seq, event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        next_seq = (row[0] + 1) if row else 1
        prev_hash = row[1] if row else "GENESIS"
        ev_hash = _hash_row(
            next_seq, ts_utc, actor, action, entity_id, payload_json, prev_hash
        )
        conn.execute(
            """INSERT INTO audit_events
               (seq, event_id, ts_utc, actor, action, entity_type, entity_id, payload_json, prev_hash, event_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                next_seq,
                event_id,
                ts_utc,
                actor,
                action,
                entity_type,
                entity_id,
                payload_json,
                prev_hash,
                ev_hash,
            ),
        )
    return event_id, ev_hash


def verify_chain(conn: sqlite3.Connection) -> tuple[bool, int | None]:
    rows = conn.execute(
        "SELECT seq, ts_utc, actor, action, entity_id, payload_json, prev_hash, event_hash FROM audit_events ORDER BY seq ASC"
    ).fetchall()
    expected_prev = "GENESIS"
    for seq, ts_utc, actor, action, entity_id, payload_json, prev_hash, ev_hash in rows:
        if prev_hash != expected_prev:
            return False, seq
        recomputed = _hash_row(seq, ts_utc, actor, action, entity_id, payload_json, prev_hash)
        if recomputed != ev_hash:
            return False, seq
        expected_prev = ev_hash
    return True, None
