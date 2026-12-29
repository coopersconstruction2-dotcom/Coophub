import argparse
import hashlib
import os
import sqlite3
from pathlib import Path

ALLOWED_RAILS = {"ach", "echeck", "wire", "bank_transfer"}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def main() -> None:
    parser = argparse.ArgumentParser(description="Record a bank-verified direct settlement.")
    parser.add_argument("--row-id", type=int, required=True, help="payout_queue.id to settle")
    parser.add_argument("--rail", required=True, help="ach | echeck | wire | bank_transfer")
    parser.add_argument("--tx-ref", required=True, help="Cleared bank/ACH/wire reference")
    parser.add_argument("--amount", type=float, required=True, help="Cleared USD amount")
    parser.add_argument("--date", required=True, help="Posting date (YYYY-MM-DD)")
    parser.add_argument("--receipt", required=True, help="Path to archived statement/receipt")
    args = parser.parse_args()

    rail = args.rail.strip().lower()
    if rail not in ALLOWED_RAILS:
        raise SystemExit(f"Blocked: rail '{rail}' is not direct-bank ({sorted(ALLOWED_RAILS)}).")

    tx_ref = args.tx_ref.strip()
    if not tx_ref or tx_ref.upper().startswith("ACTUAL_") or tx_ref.upper().startswith("TODO"):
        raise SystemExit("Blocked: provide a real cleared bank transaction reference.")

    receipt_path = Path(args.receipt).expanduser()
    if not receipt_path.is_file():
        raise SystemExit(f"Blocked: receipt not found at {receipt_path}")

    evidence_sha256 = sha256_file(receipt_path)
    db_path = Path(os.environ.get("COOP_DB_PATH", Path.home() / "coop/coop.sqlite3"))

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT id, cashout_ref, status, payment_transaction_ref FROM payout_queue WHERE id = ?",
        (args.row_id,),
    ).fetchone()

    if not row:
        raise SystemExit(f"Row id={args.row_id} not found.")
    if row["status"] == "cancelled":
        raise SystemExit(f"Blocked: row id={args.row_id} ({row['cashout_ref']}) is cancelled.")
    if row["payment_transaction_ref"]:
        raise SystemExit(f"Blocked: row id={args.row_id} already has tx_ref={row['payment_transaction_ref']}.")

    conn.execute(
        """
        UPDATE payout_queue
        SET destination = ?,
            status = 'verified_settled',
            verification_status = 'verified_settled',
            payment_transaction_ref = ?,
            payment_amount = ?,
            payment_date = ?,
            evidence_path = ?,
            evidence_sha256 = ?,
            verified_at = datetime('now')
        WHERE id = ? AND payment_transaction_ref IS NULL
        """,
        (
            "bank_transfer",
            tx_ref,
            args.amount,
            args.date,
            str(receipt_path),
            evidence_sha256,
            args.row_id,
        ),
    )
    conn.commit()
    print(f"Settled id={args.row_id} ({row['cashout_ref']}) | tx_ref={tx_ref} | sha256={evidence_sha256[:16]}...")

if __name__ == "__main__":
    main()
