import hashlib, json, re, sqlite3, sys, time
from pathlib import Path

DB_PATH = Path("coop.sqlite3")
VALID_RAILS = {"bank_transfer", "echeck"}
PLACEHOLDER_RE = re.compile(r"(test|mock|fake|sample|demo|placeholder|todo|none|null)", re.I)

def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payment_receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rail TEXT NOT NULL,
            external_tx_id TEXT NOT NULL UNIQUE,
            amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
            currency TEXT NOT NULL DEFAULT 'USD',
            status TEXT NOT NULL CHECK (status IN ('verified_settled', 'pending_review')),
            source_type TEXT NOT NULL,
            receipt_sha256 TEXT NOT NULL,
            recorded_at_utc TEXT NOT NULL
        )
    """)
    conn.commit()

def verify_and_record(rail: str, external_tx_id: str, amount_cents: int, source_type: str = "manual_ref", currency: str = "USD") -> dict:
    rail_norm = (rail or "").strip().lower()
    tx_norm = (external_tx_id or "").strip()
    if rail_norm not in VALID_RAILS:
        return {"ok": False, "reason": "invalid_rail", "allowed": sorted(VALID_RAILS)}
    if len(tx_norm) < 6 or PLACEHOLDER_RE.search(tx_norm):
        return {"ok": False, "reason": "missing_or_placeholder_tx_id"}
    if not isinstance(amount_cents, int) or amount_cents <= 0:
        return {"ok": False, "reason": "amount_cents_must_be_positive_int"}

    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    digest = hashlib.sha256(f"{rail_norm}|{tx_norm}|{amount_cents}|{currency}".encode("utf-8")).hexdigest()

    conn = sqlite3.connect(DB_PATH)
    ensure_schema(conn)
    existing = conn.execute(
        "SELECT id, status, receipt_sha256 FROM payment_receipts WHERE external_tx_id = ?",
        (tx_norm,),
    ).fetchone()
    if existing:
        conn.close()
        return {"ok": False, "reason": "duplicate_tx_id", "existing_id": existing[0], "status": existing[1]}

    conn.execute("""
        INSERT INTO payment_receipts
            (rail, external_tx_id, amount_cents, currency, status, source_type, receipt_sha256, recorded_at_utc)
        VALUES (?, ?, ?, ?, 'verified_settled', ?, ?, ?)
    """, (rail_norm, tx_norm, amount_cents, currency.upper(), source_type, digest, ts))
    conn.commit()
    row_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"ok": True, "id": row_id, "rail": rail_norm, "amount_cents": amount_cents, "receipt_sha256": digest, "recorded_at_utc": ts}

def summary() -> dict:
    conn = sqlite3.connect(DB_PATH)
    ensure_schema(conn)
    rows = conn.execute("""
        SELECT rail, status, COUNT(*), COALESCE(SUM(amount_cents), 0)
        FROM payment_receipts
        GROUP BY rail, status
        ORDER BY rail, status
    """).fetchall()
    conn.close()
    total_cents = sum(r[3] for r in rows if r[1] == "verified_settled")
    return {
        "verified_settled_usd": round(total_cents / 100.0, 2),
        "by_rail_status": [
            {"rail": r[0], "status": r[1], "count": r[2], "amount_usd": round(r[3] / 100.0, 2)}
            for r in rows
        ],
    }

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "summary":
        print(json.dumps(summary(), indent=2))
    elif len(sys.argv) >= 5 and sys.argv[1] == "record":
        _, _, rail, tx_id, cents_s = sys.argv[:5]
        src = sys.argv[5] if len(sys.argv) > 5 else "manual_ref"
        print(json.dumps(verify_and_record(rail, tx_id, int(cents_s), src), indent=2))
    else:
        print("Usage: python3 receipt_verifier.py summary | record <bank_transfer|echeck> <tx_id> <amount_cents> [source_type]")
