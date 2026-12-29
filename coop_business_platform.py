from __future__ import annotations

import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "coop_business.sqlite3"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            name TEXT NOT NULL,
            channel TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active'
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            customer_id INTEGER NOT NULL,
            offer_name TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS leads_outreach (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            source TEXT NOT NULL,
            contact_ref TEXT NOT NULL,
            need_summary TEXT NOT NULL,
            stage TEXT NOT NULL DEFAULT 'new'
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS comms_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            provider_mode TEXT NOT NULL,
            recipient_ref TEXT NOT NULL,
            message_preview TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def add_customer(name: str, channel: str = "direct", db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO customers (created_at, name, channel, status) VALUES (?, ?, ?, 'active')",
        (utc_now(), name.strip(), channel.strip()),
    )
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return {"customer_id": cid, "name": name.strip(), "channel": channel.strip(), "status": "active"}


def record_order(customer_id: int, offer_name: str, amount_cents: int, db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO orders (created_at, customer_id, offer_name, amount_cents, status) VALUES (?, ?, ?, ?, 'recorded')",
        (utc_now(), customer_id, offer_name.strip(), int(amount_cents)),
    )
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    return {
        "order_id": oid,
        "customer_id": customer_id,
        "offer_name": offer_name.strip(),
        "amount_cents": int(amount_cents),
        "status": "recorded",
    }


def add_lead(source: str, contact_ref: str, need_summary: str, db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO leads_outreach (created_at, source, contact_ref, need_summary, stage) VALUES (?, ?, ?, ?, 'qualified_intake')",
        (utc_now(), source.strip(), contact_ref.strip(), need_summary.strip()),
    )
    conn.commit()
    lid = cur.lastrowid
    conn.close()
    return {
        "lead_id": lid,
        "source": source.strip(),
        "contact_ref": contact_ref.strip(),
        "stage": "qualified_intake",
    }


def send_comm_event(recipient_ref: str, message: str, db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    webhook_url = os.getenv("COOP_COMMS_WEBHOOK_URL", "").strip()
    provider_mode = "webhook_configured" if webhook_url else "dry_run_logged"
    status = "ready_for_webhook" if webhook_url else "logged_local_only"
    preview = message.strip()[:120]

    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO comms_events (created_at, provider_mode, recipient_ref, message_preview, status) VALUES (?, ?, ?, ?, ?)",
        (utc_now(), provider_mode, recipient_ref.strip(), preview, status),
    )
    conn.commit()
    eid = cur.lastrowid
    conn.close()

    return {
        "event_id": eid,
        "provider_mode": provider_mode,
        "recipient_ref": recipient_ref.strip(),
        "status": status,
        "note": "Set COOP_COMMS_WEBHOOK_URL to connect an external messaging/automation endpoint.",
    }


def business_summary(db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    conn = init_db(db_path)
    customers = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    orders = conn.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents), 0) FROM orders").fetchone()
    leads = conn.execute("SELECT COUNT(*) FROM leads_outreach").fetchone()[0]
    comms = conn.execute("SELECT COUNT(*) FROM comms_events").fetchone()[0]
    conn.close()
    coop_db = Path(db_path).with_name("coop.sqlite3")
    payout_summary = {
        "payout_db_path": str(coop_db),
        "payout_queue_not_submitted_count": 0,
        "payout_queue_not_submitted_total": 0.0,
        "payment_requests_awaiting_count": 0,
        "payment_requests_awaiting_total": 0.0,
        "verified_settled_count": 0,
        "verified_settled_total": 0.0,
    }
    if coop_db.exists():
        pconn = sqlite3.connect(f"file:{coop_db}?mode=ro", uri=True)
        try:
            def _has_table(name: str) -> bool:
                return (
                    pconn.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (name,),
                    ).fetchone()
                    is not None
                )

            if _has_table("payout_queue"):
                q_row = pconn.execute(
                    """
                    SELECT COUNT(*), COALESCE(SUM(net_payout), 0.0)
                    FROM payout_queue
                    WHERE COALESCE(verification_status, 'not_submitted') = 'not_submitted'
                    """
                ).fetchone()
                payout_summary["payout_queue_not_submitted_count"] = q_row[0]
                payout_summary["payout_queue_not_submitted_total"] = round(float(q_row[1] or 0.0), 2)

            if _has_table("payment_requests"):
                a_row = pconn.execute(
                    """
                    SELECT COUNT(*), COALESCE(SUM(net_payout), 0.0)
                    FROM payment_requests
                    WHERE status = 'awaiting_payment'
                    """
                ).fetchone()
                payout_summary["payment_requests_awaiting_count"] = a_row[0]
                payout_summary["payment_requests_awaiting_total"] = round(float(a_row[1] or 0.0), 2)

                v_row = pconn.execute(
                    """
                    SELECT COUNT(*), COALESCE(SUM(net_payout), 0.0)
                    FROM payment_requests
                    WHERE status = 'settled'
                      AND verified_at IS NOT NULL
                      AND tx_ref IS NOT NULL
                      AND TRIM(tx_ref) != ''
                      AND UPPER(TRIM(tx_ref)) NOT LIKE 'PASTE_%'
                      AND UPPER(TRIM(tx_ref)) NOT LIKE 'REAL_%'
                      AND UPPER(TRIM(tx_ref)) NOT LIKE 'ACTUAL_%'
                    """
                ).fetchone()
                payout_summary["verified_settled_count"] = v_row[0]
                payout_summary["verified_settled_total"] = round(float(v_row[1] or 0.0), 2)
        finally:
            pconn.close()

    return {
        "db_path": str(db_path),
        "customers_count": customers,
        "orders_count": orders[0],
        "orders_total_cents": orders[1],
        "leads_count": leads,
        "comms_events_count": comms,
        **payout_summary,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Coop Business Operations, Retention & Comms CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show business CRM/order/lead/comms summary")

    p_cust = sub.add_parser("add-customer", help="Add a customer record")
    p_cust.add_argument("name")
    p_cust.add_argument("--channel", default="direct")

    p_ord = sub.add_parser("add-order", help="Record an order/offer in cents")
    p_ord.add_argument("customer_id", type=int)
    p_ord.add_argument("offer_name")
    p_ord.add_argument("amount_cents", type=int)

    p_lead = sub.add_parser("add-lead", help="Record a lead & buyer need summary")
    p_lead.add_argument("source")
    p_lead.add_argument("contact_ref")
    p_lead.add_argument("need_summary")

    p_msg = sub.add_parser("notify", help="Log or dispatch a customer/lead message event")
    p_msg.add_argument("recipient_ref")
    p_msg.add_argument("message")

    args = parser.parse_args(argv)
    if args.cmd == "status":
        print(json.dumps(business_summary(), indent=2))
    elif args.cmd == "add-customer":
        print(json.dumps(add_customer(args.name, args.channel), indent=2))
    elif args.cmd == "add-order":
        print(json.dumps(record_order(args.customer_id, args.offer_name, args.amount_cents), indent=2))
    elif args.cmd == "add-lead":
        print(json.dumps(add_lead(args.source, args.contact_ref, args.need_summary), indent=2))
    elif args.cmd == "notify":
        print(json.dumps(send_comm_event(args.recipient_ref, args.message), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
