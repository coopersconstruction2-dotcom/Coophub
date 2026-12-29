import os
import sqlite3
import sys

import coop_audit
import coop_settle


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else "coop.sqlite3"
    conn = sqlite3.connect(db_path)

    ok, bad_seq = coop_audit.verify_chain(conn)
    audit_count = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
    receipt_rows = conn.execute(
        "SELECT payout_id, rail, status, amount_cents, ext_ref, payload_hash, signature_hex, created_utc FROM payout_receipts"
    ).fetchall()

    print(f"DB: {db_path}")
    print(f"Audit chain: ok={ok}, bad_seq={bad_seq}, events={audit_count}")
    print(f"Receipts: {len(receipt_rows)}")

    owner_key_env = os.environ.get("COOP_OWNER_KEY")
    if owner_key_env and receipt_rows:
        key = owner_key_env.encode()
        bad = [r[0] for r in receipt_rows if not coop_settle.verify_receipt(key, r)]
        print(f"Receipt sig failures: {bad}")


if __name__ == "__main__":
    main()
