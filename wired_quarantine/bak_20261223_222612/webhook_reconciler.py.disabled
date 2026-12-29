import hashlib
import hmac
import json
import os
import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)
DB_PATH = os.environ.get("COOP_DB_PATH", os.path.expanduser("~/coop/coop.sqlite3"))
WEBHOOK_SECRET = os.environ.get("COOP_WEBHOOK_SECRET", "")

ALLOWED_STATUSES = {
    "awaiting_rail",
    "ready",
    "settled",
    "unverified_cashed_out",
    "test_entry",
}

def verify_signature(raw_body: bytes, sig_header: str) -> bool:
    if not WEBHOOK_SECRET or not sig_header:
        return False
    expected = hmac.new(WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig_header.strip())

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS webhook_events (
            event_id TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            received_at TEXT NOT NULL DEFAULT (datetime('now')),
            payload_sha256 TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'processed'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payout_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payout_id TEXT NOT NULL,
            from_status TEXT,
            to_status TEXT NOT NULL,
            cashout_ref TEXT,
            reason TEXT,
            changed_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_payout_idempotency
        ON payout_queue(idempotency_key)
    """)
    conn.commit()

def can_mark_bank_disbursed(external_ref: str | None) -> tuple[bool, str]:
    if os.getenv("COOP_PAYOUT_RAIL_ENABLED", "0") != "1":
        return False, "blocked:payout_rail_disabled"
    ref = (external_ref or "").strip()
    if not ref:
        return False, "blocked:missing_tx_ref"
    if ref.upper().startswith(("TEST-", "GUARD-", "LEAD-OPP-")):
        return False, "blocked:unverified_cashout_ref"
    return True, "verified"


def normalize_rail_event(payload: dict) -> dict:
    provider = (payload.get("provider") or "local_test").strip().lower()
    if provider == "stripe" and "type" in payload and "data" in payload:
        ev_type = payload.get("type", "")
        obj = (payload.get("data") or {}).get("object") or {}
        meta = obj.get("metadata") or {}
        status_map = {"payout.paid": "settled", "payout.failed": "failed", "payout.canceled": "cancelled"}
        return {
            "event_id": payload.get("id") or "",
            "provider": "stripe",
            "payout_id": str(meta.get("payout_id") or obj.get("id") or ""),
            "status": status_map.get(ev_type, "pending"),
            "cashout_ref": obj.get("id") or meta.get("cashout_ref") or "",
            "is_test": not bool(payload.get("livemode", False)),
        }
    if provider == "paypal" and "event_type" in payload:
        ev_type = payload.get("event_type", "")
        res = payload.get("resource") or {}
        item = res.get("payout_item") or {}
        status_map = {
            "PAYMENT.PAYOUTS-ITEM.SUCCEEDED": "settled",
            "PAYMENT.PAYOUTS-ITEM.FAILED": "failed",
            "PAYMENT.PAYOUTS-ITEM.UNCLAIMED": "pending",
        }
        return {
            "event_id": payload.get("id") or "",
            "provider": "paypal",
            "payout_id": str(item.get("sender_item_id") or res.get("payout_batch_id") or ""),
            "status": status_map.get(ev_type, "pending"),
            "cashout_ref": res.get("payout_item_id") or res.get("payout_batch_id") or "",
            "is_test": bool(payload.get("is_test", False)),
        }
    if provider in ("cashapp", "echeck", "bank_manual"):
        return {
            "event_id": payload.get("event_id") or "",
            "provider": provider,
            "payout_id": str(payload.get("payout_id") or ""),
            "status": payload.get("status") or "pending",
            "cashout_ref": (payload.get("cashout_ref") or "").strip(),
            "is_test": bool(payload.get("is_test", False)),
        }
    return payload

@app.post("/webhooks/payout-rail")
def payout_webhook():
    raw_body = request.get_data()
    if not verify_signature(raw_body, request.headers.get("X-Coop-Signature", "")):
        return jsonify({"error": "invalid_signature"}), 401

    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return jsonify({"error": "invalid_json"}), 400

    if callable(globals().get("normalize_rail_event")):
        data = normalize_rail_event(data)
    event_id = (data.get("event_id") or "").strip()
    provider = (data.get("provider") or "unknown").strip()
    payout_id = (data.get("payout_id") or "").strip()
    target_status = (data.get("status") or "").strip()
    cashout_ref = (data.get("cashout_ref") or "").strip()
    is_test = bool(data.get("is_test", False))

    if not event_id or not payout_id or target_status not in ALLOWED_STATUSES:
        return jsonify({"error": "invalid_payload"}), 400

    if target_status == "settled" and not cashout_ref:
        target_status = "unverified_cashed_out"
    if is_test:
        return jsonify({
            "ok": False,
            "error": "test_mutation_blocked",
            "reason": "blocked:test_event_cannot_mutate_payout_queue",
        }), 409

    payload_hash = hashlib.sha256(raw_body).hexdigest()

    with get_conn() as conn:
        ensure_schema(conn)
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO webhook_events (event_id, provider, payload_sha256)
            VALUES (?, ?, ?)
            """,
            (event_id, provider, payload_hash),
        )
        if cur.rowcount == 0:
            return jsonify({"ok": True, "deduplicated": True, "event_id": event_id}), 200

        row = conn.execute(
            "SELECT status, cashout_ref FROM payout_queue WHERE id = ?",
            (payout_id,),
        ).fetchone()
        if not row:
            return jsonify({"error": "payout_not_found"}), 404

        prev_status = row["status"]
        final_ref = cashout_ref or row["cashout_ref"]
    if target_status == "settled":
        ok, reason = can_mark_bank_disbursed(final_ref)
        if not ok:
            conn.execute(
                """
                INSERT INTO payout_audit_log (payout_id, from_status, to_status, cashout_ref, reason)
                VALUES (?, ?, ?, ?, ?)
                """,
                (payout_id, prev_status, prev_status, final_ref or None, reason if str(reason).startswith("blocked:") else f"blocked:{reason}"),
            )
            conn.commit()
            return jsonify({"ok": False, "error": "payout_rail_disabled", "reason": reason}), 409

        ref_upper = (final_ref or cashout_ref or "").upper()
        if is_test or ref_upper.startswith(("TEST-", "GUARD-", "LEAD-OPP-")):
            conn.rollback()
            return jsonify({
                "ok": False,
                "error": "test_mutation_blocked",
                "payout_id": payout_id,
                "cashout_ref": final_ref or cashout_ref,
                "reason": "blocked:test_event_cannot_mutate_payout_queue",
            }), 409

        conn.execute(
            """
            UPDATE payout_queue
               SET status = ?, cashout_ref = ?
             WHERE id = ?
            """,
            (target_status, final_ref, payout_id),
        )
        conn.execute(
            """
            INSERT INTO payout_audit_log (payout_id, from_status, to_status, cashout_ref, reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payout_id, prev_status, target_status, final_ref or None, f"webhook:{provider}:{event_id}"),
        )
        conn.commit()

    return jsonify({
        "ok": True,
        "payout_id": payout_id,
        "from_status": prev_status,
        "to_status": target_status,
        "cashout_ref": final_ref or None,
    }), 200

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("COOP_WEBHOOK_PORT", "5055")))
