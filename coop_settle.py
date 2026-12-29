import hashlib
import hmac
import json
import sqlite3
from datetime import datetime, timezone

import coop_audit
import coop_policy
import coop_receipts


def record_payout_receipt(
    conn: sqlite3.Connection,
    ctx: coop_policy.PolicyContext,
    owner_key: bytes,
    payout_id: str,
    rail: str,
    status: str,
    amount_cents: int,
    ext_ref: str | None = None,
    approved_by_owner: bool = False,
):
    scope = "payout_settle" if status in ("sent", "verified") else "payout_propose"
    coop_policy.authorize(
        ctx,
        scope=scope,
        amount_cents=amount_cents,
        approved_by_owner=approved_by_owner,
    )

    created_utc = datetime.now(timezone.utc).isoformat()
    receipt_body = {
        "payout_id": payout_id,
        "rail": rail,
        "status": status,
        "amount_cents": amount_cents,
        "ext_ref": ext_ref,
        "created_utc": created_utc,
    }
    payload_hash, sig_hex = coop_receipts.sign_receipt(owner_key, receipt_body)

    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO payout_receipts
               (payout_id, rail, status, amount_cents, ext_ref, payload_hash, signature_hex, created_utc)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (payout_id, rail, status, amount_cents, ext_ref, payload_hash, sig_hex, created_utc),
        )
        coop_audit.append_event(
            conn,
            actor=ctx.worker_role,
            action=f"payout_{status}",
            entity_type="payout",
            entity_id=payout_id,
            payload={"rail": rail, "amount_cents": amount_cents, "ext_ref": ext_ref, "payload_hash": payload_hash},
        )
    return payload_hash, sig_hex


def verify_receipt(owner_key: bytes, row: tuple) -> bool:
    payout_id, rail, status, amount_cents, ext_ref, payload_hash, signature_hex, created_utc = row
    receipt_body = {
        "payout_id": payout_id,
        "rail": rail,
        "status": status,
        "amount_cents": amount_cents,
        "ext_ref": ext_ref,
        "created_utc": created_utc,
    }
    canonical = json.dumps(receipt_body, sort_keys=True, separators=(",", ":")).encode()
    expected_hash = hashlib.sha256(canonical).hexdigest()
    if expected_hash != payload_hash:
        return False
    expected_sig = hmac.new(owner_key, payload_hash.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected_sig, signature_hex)
