#!/usr/bin/env python3
"""Stage and inspect earned or expected payouts in ~/coop/app/coop.sqlite3 (payout_queue)."""
import argparse
import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coop as core

ALLOWED_DESTINATIONS = ("cash_app", "paypal", "echeck")


def now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def stage_payout(
    gross_payout: float,
    destination: str,
    actual_cost: float = 0.0,
    source_db: str = "coop_hustle",
    source_task_id: int = 0,
    note: str = "",
    apply_share: bool = False,
) -> int:
    core.init()
    dest = destination.strip().lower()
    if dest not in ALLOWED_DESTINATIONS:
        raise ValueError(f"Destination must be one of {ALLOWED_DESTINATIONS}, got '{destination}'")

    gross = round(float(gross_payout), 2)
    cost = round(float(actual_cost), 2)
    coop_share = round(max(0.0, (gross - cost) * 0.15), 2) if apply_share else 0.0
    net = round(max(0.0, gross - cost - coop_share), 2)

    ts = now_str()
    seed = f"{source_db}:{source_task_id}:{gross}:{dest}:{ts}:{note}"
    idem_key = "payout_" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]

    with core.connect() as conn:
        cur = conn.execute(
            """INSERT INTO payout_queue
               (source_db, source_task_id, idempotency_key, mode, gross_payout, actual_cost,
                coop_share_15, net_payout, destination, status, cashout_ref, created_at,
                verification_status, verification_notes)
               VALUES (?, ?, ?, 'live', ?, ?, ?, ?, ?, 'ready', NULL, ?, 'not_submitted', ?)""",
            (source_db, int(source_task_id), idem_key, gross, cost, coop_share, net, dest, ts, note or None),
        )
        row_id = cur.lastrowid

    print(
        f"[STAGED PAYOUT #{row_id}] gross=${gross:.2f} | cost=${cost:.2f} | "
        f"share=${coop_share:.2f} | net=${net:.2f} | dest={dest} | status=ready"
    )
    return row_id


def list_payouts(limit: int = 10) -> None:
    core.init()
    with core.connect() as conn:
        rows = conn.execute(
            """SELECT id, source_db, gross_payout, actual_cost, coop_share_15, net_payout,
                      destination, status, verification_status, created_at, verification_notes
               FROM payout_queue ORDER BY id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    if not rows:
        print("No rows in payout_queue.")
        return
    for r in rows:
        print(
            f"#{r['id']} | {r['status']} | {r['destination']} | gross=${r['gross_payout']:.2f} "
            f"| net=${r['net_payout']:.2f} | ver={r['verification_status']} | {r['created_at']}"
            + (f" | {r['verification_notes']}" if r["verification_notes"] else "")
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage and view payouts in payout_queue.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Stage a new payout entry")
    p_add.add_argument("--gross", type=float, required=True, help="Gross payout amount (e.g., 150.00)")
    p_add.add_argument("--cost", type=float, default=0.0, help="Actual cost incurred")
    p_add.add_argument("--dest", choices=ALLOWED_DESTINATIONS, default="cash_app", help="Payout destination")
    p_add.add_argument("--source-db", default="coop_hustle", help="Source label")
    p_add.add_argument("--task-id", type=int, default=0, help="Source task ID if any")
    p_add.add_argument("--note", default="", help="Description or job/contract reference")
    p_add.add_argument("--apply-share", action="store_true", help="Calculate 15% share on net before share")

    p_ls = sub.add_parser("list", help="List recent payout_queue records")
    p_ls.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()
    if args.cmd == "add":
        stage_payout(
            gross_payout=args.gross,
            destination=args.dest,
            actual_cost=args.cost,
            source_db=args.source_db,
            source_task_id=args.task_id,
            note=args.note,
            apply_share=args.apply_share,
        )
    elif args.cmd == "list":
        list_payouts(limit=args.limit)


if __name__ == "__main__":
    main()
