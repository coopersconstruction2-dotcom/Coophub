#!/usr/bin/env python3
"""Local SQLite daily-pay task & offer queue for Coop. Manual review only; no auto sends or payouts."""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path.home() / "coop" / "coop.sqlite3"


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_pay_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            lane TEXT NOT NULL,
            payout_rail TEXT NOT NULL DEFAULT 'Cash App',
            target_amount REAL NOT NULL DEFAULT 0.0,
            is_test INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'queued_manual_review',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def add_daily_item(
    title: str,
    lane: str,
    payout_rail: str = "Cash App",
    target_amount: float = 0.0,
    is_test: bool = True,
    notes: str = "",
    db_path: Path = DB_PATH,
) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO daily_pay_queue
                (title, lane, payout_rail, target_amount, is_test, status, notes, created_at)
            VALUES (?, ?, ?, ?, ?, 'queued_manual_review', ?, ?)
            """,
            (title, lane, payout_rail, float(target_amount), 1 if is_test else 0, notes, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def mark_cleared(
    item_id: int,
    amount: float | None = None,
    ref_note: str = "",
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM daily_pay_queue WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise ValueError(f"No daily_pay_queue item found with id={item_id}")
        new_amount = float(amount) if amount is not None else float(row["target_amount"])
        stamp = datetime.now(timezone.utc).isoformat()
        extra = f" | cleared_at={stamp}" + (f" | ref={ref_note}" if ref_note else "")
        merged_notes = (row["notes"] or "") + extra
        conn.execute(
            """
            UPDATE daily_pay_queue
            SET is_test = 0,
                status = 'cleared_verified',
                target_amount = ?,
                notes = ?
            WHERE id = ?
            """,
            (new_amount, merged_notes, item_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM daily_pay_queue WHERE id = ?", (item_id,)).fetchone()
        return dict(updated)



def summarize_daily_items(db_path: Path = DB_PATH) -> dict[str, Any]:
    items = list_daily_items(db_path)
    cleared = [i for i in items if int(i["is_test"]) == 0 and i["status"] == "cleared_verified"]
    queued = [i for i in items if not (int(i["is_test"]) == 0 and i["status"] == "cleared_verified")]
    return {
        "total_items": len(items),
        "queued_or_test_count": len(queued),
        "queued_or_test_amount": sum(float(i["target_amount"]) for i in queued),
        "cleared_verified_count": len(cleared),
        "cleared_verified_amount": sum(float(i["target_amount"]) for i in cleared),
    }


def build_item_brief(item_id: int, db_path: Path = DB_PATH) -> dict[str, Any]:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from coop_local_adapter import generate_local_brief
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM daily_pay_queue WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise ValueError(f"No daily_pay_queue item found with id={item_id}")
    item = dict(row)
    return generate_local_brief(
        f"Daily Pay Queue #{item['id']}: {item['title']}",
        [
            {"source": "daily_pay_queue", "item": item},
            {"source": "payout_policy", "rails": ["Cash App", "PayPal", "eCheck"], "rule": "keep_test_separate_from_verified_cash"},
        ],
    )


def format_daily_table(db_path: Path = DB_PATH) -> str:
    items = list_daily_items(db_path)
    lines = ["ID | LANE | RAIL | TARGET | TEST | STATUS | TITLE"]
    for i in items:
        lines.append(
            f"{i['id']} | {i['lane']} | {i['payout_rail']} | ${float(i['target_amount']):.2f} | {i['is_test']} | {i['status']} | {i['title']}"
        )
    return "\n".join(lines)

def list_daily_items(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM daily_pay_queue ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage Coop daily_pay_queue items.")
    parser.add_argument("--add", type=str, help="Title of a new daily-pay task or offer to add")
    parser.add_argument("--lane", type=str, default="general_daily", help="Lane name (e.g., ai_studies, direct_offer)")
    parser.add_argument("--rail", type=str, default="Cash App", help="Payout rail (Cash App, PayPal, eCheck)")
    parser.add_argument("--target", type=float, default=0.0, help="Target payout amount")
    parser.add_argument("--real", action="store_true", help="Mark new item as non-test (is_test=0)")
    parser.add_argument("--clear", type=int, help="Item ID to mark as cleared_verified (is_test=0)")
    parser.add_argument("--amount", type=float, help="Optional verified cleared amount")
    parser.add_argument("--ref", type=str, default="", help="Optional payout/receipt reference note")
    parser.add_argument("--brief", type=int, help="Generate local structured brief for queue item ID")
    parser.add_argument("--summary", action="store_true", help="Print queue vs verified cleared totals")
    parser.add_argument("--table", action="store_true", help="Print compact table view")
    parser.add_argument("--notes", type=str, default="", help="Optional notes for new item")
    args = parser.parse_args()

    if not list_daily_items():
        add_daily_item(
            title="AI Evaluation & Paid Studies Daily Check",
            lane="ai_studies",
            payout_rail="Cash App",
            target_amount=50.0,
            is_test=True,
            notes="Manual review before starting tasks; keep test/planned rows separate from cleared cash.",
        )
        add_daily_item(
            title="Daily Pay Offer / Slot Packet Review",
            lane="direct_offer",
            payout_rail="Cash App",
            target_amount=100.0,
            is_test=True,
            notes="Confirm offer terms, delivery link, and settlement rail (Cash App, PayPal, eCheck).",
        )

    if args.add:
        add_daily_item(
            title=args.add,
            lane=args.lane,
            payout_rail=args.rail,
            target_amount=args.target,
            is_test=not args.real,
            notes=args.notes,
        )

    if args.clear is not None:
        mark_cleared(args.clear, amount=args.amount, ref_note=args.ref)

    if args.brief is not None:
        print(json.dumps(build_item_brief(args.brief), indent=2))
    elif args.table:
        print(format_daily_table())
    elif args.summary:
        print(json.dumps(summarize_daily_items(), indent=2))
    else:
        print(json.dumps(list_daily_items(), indent=2))
