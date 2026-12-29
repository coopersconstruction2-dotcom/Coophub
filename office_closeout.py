import csv
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "app" / "coop_travel.sqlite3"
CSV_PATH = Path(__file__).resolve().parent / "office_bank_batch.csv"


def ensure_columns(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(revenue_ledger)")}
    with conn:
        if "bank_batch_ref" not in cols:
            conn.execute("ALTER TABLE revenue_ledger ADD COLUMN bank_batch_ref TEXT")
        if "bank_settled_at" not in cols:
            conn.execute("ALTER TABLE revenue_ledger ADD COLUMN bank_settled_at TEXT")


def export_batch() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        ensure_columns(conn)
        rows = conn.execute(
            """
            SELECT ledger_id, source_channel, revenue_type,
                   coop_earnings_cents, superbuddy71_share_cents,
                   verification_ref, notes, created_at
            FROM revenue_ledger
            WHERE verification_status = 'verified_settled'
              AND bank_settled_at IS NULL
            ORDER BY created_at ASC
            """
        ).fetchall()
        with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "ledger_id",
                    "source_channel",
                    "revenue_type",
                    "coop_earnings_cents",
                    "superbuddy71_share_cents",
                    "verification_ref",
                    "notes",
                    "created_at",
                ],
            )
            writer.writeheader()
            for r in rows:
                writer.writerow(dict(r))
        print(f"Exported {len(rows)} verified_settled rows to {CSV_PATH}")
    finally:
        conn.close()


def stamp_batch(batch_ref: str) -> None:
    ref = batch_ref.strip()
    if not ref:
        raise ValueError("batch_ref is required")
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(DB_PATH)
    try:
        ensure_columns(conn)
        with conn:
            cur = conn.execute(
                """
                UPDATE revenue_ledger
                SET bank_batch_ref = ?, bank_settled_at = ?
                WHERE verification_status = 'verified_settled'
                  AND bank_settled_at IS NULL
                """,
                (ref, now),
            )
        print(f"Stamped {cur.rowcount} rows with bank_batch_ref={ref}")
    finally:
        conn.close()


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("export", "stamp"):
        print("Usage: python office_closeout.py export | stamp <BATCH_REF>", file=sys.stderr)
        return 2
    if sys.argv[1] == "export":
        export_batch()
        return 0
    if len(sys.argv) < 3:
        print("Usage: python office_closeout.py stamp <BATCH_REF>", file=sys.stderr)
        return 2
    stamp_batch(sys.argv[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
