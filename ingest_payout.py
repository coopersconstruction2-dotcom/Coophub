#!/usr/bin/env python3
"""Ingest normalized payout/ledger entries into coop.sqlite3 with idempotency."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

ALLOWED_RAILS = {
    "stripe",
    "cash_app",
    "paypal",
    "echeck",
    "affiliate",
    "eval_panel",
    "other",
}

ALLOWED_STATUSES = {
    "pending",
    "verified_settled",
    "unverified_cashed_out",
    "test_entry",
    "refunded",
    "disputed",
}


def ingest_record(conn: sqlite3.Connection, rec: dict) -> str:
    tenant_id = (rec.get("tenant_id") or "coop_primary").strip()
    invoice_id = (rec.get("invoice_id") or "").strip() or None
    rail = (rec.get("rail") or "other").strip().lower()
    settlement_ref = (rec.get("settlement_ref") or "").strip() or None
    status = (rec.get("status") or "pending").strip()
    notes = (rec.get("notes") or "").strip() or None

    if rail not in ALLOWED_RAILS:
        raise ValueError(f"Unsupported rail '{rail}'. Allowed: {sorted(ALLOWED_RAILS)}")
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported status '{status}'. Allowed: {sorted(ALLOWED_STATUSES)}")
    if status == "verified_settled" and not settlement_ref:
        raise ValueError("settlement_ref is required when status is 'verified_settled'.")

    gross = float(rec.get("gross_amount", 0.0))
    fee = float(rec.get("fee_amount", 0.0))
    net = float(rec["net_amount"]) if rec.get("net_amount") is not None else round(gross - fee, 2)

    cur = conn.execute("SELECT 1 FROM tenants WHERE tenant_id = ?", (tenant_id,))
    if not cur.fetchone():
        raise ValueError(f"Unknown tenant_id '{tenant_id}'. Clone or seed it first.")

    # Deduplicate when a settlement_ref is provided
    if settlement_ref:
        existing = conn.execute(
            """
            SELECT id, status FROM ledger_entries
            WHERE tenant_id = ? AND rail = ? AND settlement_ref = ?
            """,
            (tenant_id, rail, settlement_ref),
        ).fetchone()
        if existing:
            row_id, prev_status = existing
            verified_at_sql = "datetime('now')" if status == "verified_settled" else "verified_at"
            conn.execute(
                f"""
                UPDATE ledger_entries
                SET invoice_id = COALESCE(?, invoice_id),
                    gross_amount = ?,
                    fee_amount = ?,
                    net_amount = ?,
                    status = ?,
                    verified_at = {verified_at_sql},
                    notes = COALESCE(?, notes)
                WHERE id = ?
                """,
                (invoice_id, gross, fee, net, status, notes, row_id),
            )
            return f"updated:{row_id} ({prev_status} -> {status})"

    verified_at = rec.get("verified_at")
    if status == "verified_settled" and not verified_at:
        cur = conn.execute(
            """
            INSERT INTO ledger_entries (
              tenant_id, invoice_id, rail, settlement_ref,
              gross_amount, fee_amount, net_amount, status, verified_at, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), ?)
            """,
            (tenant_id, invoice_id, rail, settlement_ref, gross, fee, net, status, notes),
        )
    else:
        cur = conn.execute(
            """
            INSERT INTO ledger_entries (
              tenant_id, invoice_id, rail, settlement_ref,
              gross_amount, fee_amount, net_amount, status, verified_at, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tenant_id, invoice_id, rail, settlement_ref, gross, fee, net, status, verified_at, notes),
        )
    return f"inserted:{cur.lastrowid} ({status})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest JSON payout record(s) into SQLite.")
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    parser.add_argument("--json-file", type=Path, help="Path to JSON object or list of objects.")
    args = parser.parse_args()

    if args.json_file:
        payload = json.loads(args.json_file.read_text(encoding="utf-8"))
    else:
        raw = sys.stdin.read().strip()
        if not raw:
            raise SystemExit("Provide --json-file or JSON on stdin.")
        payload = json.loads(raw)

    records = payload if isinstance(payload, list) else [payload]

    conn = sqlite3.connect(args.db)
    try:
        conn.execute("BEGIN IMMEDIATE")
        results = [ingest_record(conn, rec) for rec in records]
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    for line in results:
        print(line)


if __name__ == "__main__":
    main()
