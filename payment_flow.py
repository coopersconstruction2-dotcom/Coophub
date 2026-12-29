import re
import os
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
import uuid

COOP_DIR = Path.home() / "coop"
if str(COOP_DIR) not in sys.path:
    sys.path.insert(0, str(COOP_DIR))

from payout_helper import build_payment_instructions, compute_split

DB_PATH = COOP_DIR / "coop.sqlite3"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_requests_table(db_path: Path = DB_PATH) -> None:
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS payment_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ref_code TEXT UNIQUE NOT NULL,
                rail TEXT NOT NULL,
                recipient_label TEXT NOT NULL,
                gross_payout REAL NOT NULL,
                actual_cost REAL NOT NULL,
                coop_share_15 REAL NOT NULL,
                net_payout REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'awaiting_payment',
                tx_ref TEXT,
                created_at TEXT NOT NULL,
                verified_at TEXT
            )
            """
        )




def _ensure_ref_code(ref_code: str | None) -> str:
    cleaned = (ref_code or "").strip()
    if cleaned:
        return cleaned
    return f"COOP-{uuid.uuid4().hex[:8].upper()}"


def create_payment_request(
    ref_code: str,
    rail: str,
    recipient_label: str,
    gross,
    cost="0.00",
    share_rate="0.00",
    cashtag: str = "",
    paypal_handle_or_email: str = "",
    echeck_note: str = "",
    db_path: Path = DB_PATH,
) -> dict:
    init_requests_table(db_path)
    ref_code = _ensure_ref_code(ref_code)
    split = compute_split(gross, cost, share_rate)
    instructions = build_payment_instructions(
        rail=rail,
        amount=split["gross_payout"],
        recipient_label=recipient_label,
        reference=ref_code,
        cashtag=cashtag,
        paypal_handle_or_email=paypal_handle_or_email,
        echeck_note=echeck_note,
    )
    initial_status = "echeck_pending_clearing" if rail.strip().lower() == "echeck" else "awaiting_payment"
    now = utc_now()
    with sqlite3.connect(str(db_path)) as conn:
        try:
            conn.execute(
                """
                INSERT INTO payment_requests (
                    ref_code, rail, recipient_label, gross_payout, actual_cost,
                    coop_share_15, net_payout, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ref_code,
                    rail.strip().lower(),
                    recipient_label,
                    split["gross_payout"],
                    split["actual_cost"],
                    split["coop_share_15"],
                    split["net_payout"],
                    initial_status,
                    now,
                ),
            )
        except sqlite3.IntegrityError:
            row = conn.execute(
                "SELECT status, gross_payout, coop_share_15, net_payout FROM payment_requests WHERE ref_code = ?",
                (ref_code,),
            ).fetchone()
            if row:
                return {
                    "ref_code": ref_code,
                    "rail": rail.strip().lower(),
                    "status": row[0],
                    "deduplicated": True,
                    "split": {
                        "gross_payout": row[1],
                        "coop_share_15": row[2],
                        "net_payout": row[3],
                    },
                    "instructions": instructions,
                }
            raise
    return {
        "ref_code": ref_code,
        "rail": rail.strip().lower(),
        "status": initial_status,
        "split": split,
        "instructions": instructions,
    }


def mark_payment_verified(ref_code: str, tx_ref: str, db_path: Path = DB_PATH) -> dict:
    tx_clean = (tx_ref or '').strip()
    require_ext = os.getenv('REQUIRE_EXTERNAL_TX_ID', '1') == '1'
    bad_ref = re.compile(r'^(?:test|mock|fake|none|null|manual|unverified|demo)(?:[-_:\s]|$)', re.I)
    if require_ext and (len(tx_clean) < 6 or bad_ref.match(tx_clean)):
        raise ValueError(f'Rejected unverified tx_ref={tx_ref!r}')
    init_requests_table(db_path)
    now = utc_now()
    with sqlite3.connect(str(db_path)) as conn:
        cur = conn.execute(
            """
            UPDATE payment_requests
            SET status = 'paid_verified', tx_ref = ?, verified_at = ?
            WHERE ref_code = ?
            """,
            (tx_clean, now, ref_code),
        )
        if cur.rowcount == 0:
            raise ValueError(f"No payment request found for ref_code={ref_code!r}")
    return {"ref_code": ref_code, "status": "paid_verified", "tx_ref": tx_clean, "verified_at": now}


if __name__ == "__main__":
    sample = create_payment_request(
        ref_code=f"DEMO-{uuid.uuid4().hex[:6].upper()}",
        rail="paypal",
        recipient_label="Sample Client",
        gross="40.00",
        cost="0.00",
        share_rate="0.00",
    )
    print(json.dumps(sample, indent=2))
