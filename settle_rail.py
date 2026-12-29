import sqlite3, sys
from payout_guard import assert_settlement_allowed

def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python3 settle_rail.py <destination_or_rail> <ACTUAL_REF> [queue_id] [amount]", file=sys.stderr)
        return 2

    rail_or_dest = sys.argv[1].strip()
    tx_ref = sys.argv[2].strip()
    queue_id = sys.argv[3].strip() if len(sys.argv) > 3 else None
    amount = float(sys.argv[4]) if len(sys.argv) > 4 else None

    assert_settlement_allowed("verified_settled", tx_ref)

    conn = sqlite3.connect("coop.sqlite3")
    try:
        cur = conn.cursor()
        if queue_id:
            if amount is not None:
                cur.execute(
                    """UPDATE payout_queue
                       SET status='verified_settled',
                           verification_status='verified',
                           payment_transaction_ref=?,
                           cashout_ref=COALESCE(NULLIF(cashout_ref,''), ?),
                           payment_amount=?,
                           payment_date=COALESCE(payment_date, date('now')),
                           verified_at=datetime('now')
                       WHERE id=?""",
                    (tx_ref, tx_ref, amount, queue_id),
                )
            else:
                cur.execute(
                    """UPDATE payout_queue
                       SET status='verified_settled',
                           verification_status='verified',
                           payment_transaction_ref=?,
                           cashout_ref=COALESCE(NULLIF(cashout_ref,''), ?),
                           verified_at=datetime('now')
                       WHERE id=?""",
                    (tx_ref, tx_ref, queue_id),
                )
        else:
            cur.execute(
                """UPDATE payout_queue
                   SET status='verified_settled',
                       verification_status='verified',
                       payment_transaction_ref=?,
                       verified_at=datetime('now')
                   WHERE destination=?
                     AND status='ready'
                     AND COALESCE(TRIM(payment_transaction_ref), TRIM(cashout_ref), '') != ''""",
                (tx_ref, rail_or_dest),
            )
        conn.commit()
        print(f"Updated {cur.rowcount} row(s) for destination={rail_or_dest} ref={tx_ref}")
    finally:
        conn.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
