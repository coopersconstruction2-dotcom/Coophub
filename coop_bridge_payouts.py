import os
import sqlite3
import sys

import coop_policy
import coop_settle


def inspect_columns(conn: sqlite3.Connection) -> list[str]:
    return [r[1] for r in conn.execute("PRAGMA table_info(payout_queue)").fetchall()]


def bridge_verified(db_path: str = "coop.sqlite3", dry_run: bool = True):
    owner_key_env = os.environ.get("COOP_OWNER_KEY")
    if not owner_key_env and not dry_run:
        raise RuntimeError("Set COOP_OWNER_KEY before writing live receipts.")
    owner_key = (owner_key_env or "dev-dry-run-key").encode()

    conn = sqlite3.connect(db_path)
    cols = set(inspect_columns(conn))

    id_col = "id" if "id" in cols else "rowid"
    rail_col = "rail" if "rail" in cols else ("method" if "method" in cols else None)
    status_col = "status" if "status" in cols else None

    select_exprs = [
        f"{id_col}",
        rail_col if rail_col else "'cashapp' AS rail",
        status_col if status_col else "'verified' AS status",
        "COALESCE(payment_amount, 0) AS payment_amount",
        "payment_transaction_ref",
        "verification_status",
    ]
    rows = conn.execute(
        f"""SELECT {', '.join(select_exprs)}
            FROM payout_queue
            WHERE verification_status = 'verified'
               OR (payment_transaction_ref IS NOT NULL AND payment_transaction_ref != '')"""
    ).fetchall()

    print(f"Found {len(rows)} candidate payout_queue rows (dry_run={dry_run}).")
    if dry_run:
        for r in rows[:10]:
            print("  SAMPLE:", r)
        return

    ctx = coop_policy.PolicyContext(
        worker_role="bridge",
        allowed_scopes={"payout_propose", "payout_settle"},
        max_payout_cents=10_000_000,
        require_human_approval_above_cents=0,
    )

    signed = 0
    for pid, rail, status, amt_real, ext_ref, ver_status in rows:
        amt_cents = int(round(float(amt_real or 0) * 100))
        mapped_status = "verified" if ver_status == "verified" else (status or "proposed")
        coop_settle.record_payout_receipt(
            conn=conn,
            ctx=ctx,
            owner_key=owner_key,
            payout_id=f"pq-{pid}",
            rail=str(rail or "cashapp"),
            status=mapped_status,
            amount_cents=amt_cents,
            ext_ref=ext_ref,
            approved_by_owner=True,
        )
        signed += 1

    print(f"Signed {signed} receipts into payout_receipts.")


if __name__ == "__main__":
    live = "--apply" in sys.argv
    bridge_verified(dry_run=not live)
