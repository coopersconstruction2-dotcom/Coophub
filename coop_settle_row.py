import argparse
import os
import sqlite3

import coop_policy
import coop_settle


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="coop.sqlite3")
    parser.add_argument("--rowid", type=int, required=True)
    parser.add_argument("--rail", choices=["cashapp", "paypal", "echeck"], required=True)
    parser.add_argument("--status", choices=["proposed", "sent", "verified", "unverified"], required=True)
    parser.add_argument("--amount-cents", type=int, required=True)
    parser.add_argument("--ext-ref", default=None)
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--update-queue", action="store_true")
    args = parser.parse_args()

    owner_key_env = os.environ.get("COOP_OWNER_KEY")
    if not owner_key_env:
        raise RuntimeError("Set COOP_OWNER_KEY before signing receipts.")

    ctx = coop_policy.PolicyContext(
        worker_role="operator",
        allowed_scopes={"payout_propose", "payout_settle"},
        max_payout_cents=10_000_000,
        require_human_approval_above_cents=10_000,
    )

    conn = sqlite3.connect(args.db)
    payout_id = f"pq-{args.rowid}"
    payload_hash, sig = coop_settle.record_payout_receipt(
        conn=conn,
        ctx=ctx,
        owner_key=owner_key_env.encode(),
        payout_id=payout_id,
        rail=args.rail,
        status=args.status,
        amount_cents=args.amount_cents,
        ext_ref=args.ext_ref,
        approved_by_owner=args.approve,
    )

    if args.update_queue:
        with conn:
            conn.execute(
                """UPDATE payout_queue
                   SET verification_status = ?,
                       payment_transaction_ref = COALESCE(?, payment_transaction_ref),
                       payment_amount = ?,
                       verified_at = CASE WHEN ? = 'verified' THEN datetime('now') ELSE verified_at END
                   WHERE rowid = ?""",
                (args.status, args.ext_ref, args.amount_cents / 100.0, args.status, args.rowid),
            )

    print(f"Recorded {payout_id} ({args.status}) hash={payload_hash[:12]}... sig={sig[:12]}...")


if __name__ == "__main__":
    main()
