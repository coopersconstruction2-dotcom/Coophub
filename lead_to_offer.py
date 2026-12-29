from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys

COOP_DIR = Path.home() / "coop"
if str(COOP_DIR) not in sys.path:
    sys.path.insert(0, str(COOP_DIR))

from offer_builder import build_client_offer

DB_PATH = COOP_DIR / "coop.sqlite3"


def init_leads_table(db_path: Path = DB_PATH) -> None:
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS real_leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ref_code TEXT UNIQUE NOT NULL,
                source_channel TEXT NOT NULL,
                client_name TEXT NOT NULL,
                summary TEXT NOT NULL,
                quoted_amount REAL NOT NULL,
                rail TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'offer_sent',
                created_at TEXT NOT NULL
            )
            """
        )


def log_lead_and_offer(
    ref_code: str,
    source_channel: str,
    client_name: str,
    summary: str,
    deliverables: list[str],
    price_dollars: str,
    rail: str = "paypal",
    cashtag: str = "",
    paypal_handle_or_email: str = "",
    echeck_note: str = "",
    share_rate: str = "0.00",
    db_path: Path = DB_PATH,
) -> dict:
    init_leads_table(db_path)
    offer = build_client_offer(
        ref_code=ref_code,
        client_name=client_name,
        service_title=summary,
        deliverables=deliverables,
        price_dollars=price_dollars,
        rail=rail,
        cashtag=cashtag,
        paypal_handle_or_email=paypal_handle_or_email,
        echeck_note=echeck_note,
        cost_dollars="0.00",
        share_rate=share_rate,
        db_path=db_path,
    )
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO real_leads (
                ref_code, source_channel, client_name, summary,
                quoted_amount, rail, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'offer_sent', ?)
            """,
            (
                ref_code,
                source_channel.strip(),
                client_name.strip(),
                summary.strip(),
                float(offer["gross_payout"]),
                rail.strip().lower(),
                now,
            ),
        )
    return {
        "ref_code": ref_code,
        "source_channel": source_channel,
        "client_name": client_name,
        "quoted_amount": offer["gross_payout"],
        "brief_path": offer["brief_path"],
        "status": "offer_sent",
    }


def list_unpaid_requests(db_path: Path = DB_PATH) -> list[tuple]:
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
        return conn.execute(
            """
            SELECT ref_code, rail, recipient_label, gross_payout, net_payout, status
            FROM payment_requests
            WHERE status != 'paid_verified'
            ORDER BY id DESC
            """
        ).fetchall()


if __name__ == "__main__":
    print("Unpaid payment_requests:", json.dumps(list_unpaid_requests(), indent=2))
