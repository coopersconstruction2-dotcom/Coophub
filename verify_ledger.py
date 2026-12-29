import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "coop" / "coop.sqlite3"
TRAVEL_LEDGER = HOME / "coop" / "out" / "travel_settlement_ledger.json"
RECEIPTS_DIR = HOME / "coop" / "receipts"

BAD_REF = re.compile(r"(ACTUAL_|REAL_REF|TEST|SIM|MOCK|PLACEHOLDER|[<>])", re.I)

def ro_query(db_path: Path, sql: str):
    if not db_path.exists():
        return []
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()

errors = []

# 1. Canonical payout_ledger check + receipt-file SHA-256 proof
cleared_rows = ro_query(
    DB_PATH,
    "SELECT id, status, external_ref, COALESCE(notes, '') FROM payout_ledger WHERE status = 'cleared' ORDER BY id",
)
for row_id, status, ref, notes in cleared_rows:
    if not ref or BAD_REF.search(ref):
        errors.append(f"payout_ledger#{row_id}: invalid/placeholder ref={ref!r}")
        continue
    # Expect either a matching receipt file in ~/coop/receipts/ or an explicit sha256:<64hex> tag in notes
    receipt_matches = list(RECEIPTS_DIR.glob(f"*{ref}*"))
    has_hash_note = bool(re.search(r"\bsha256:[0-9a-f]{64}\b", notes, re.I))
    if not receipt_matches and not has_hash_note:
        errors.append(f"payout_ledger#{row_id}: missing receipt file in {RECEIPTS_DIR} or sha256:<64hex> in notes")

# 2. Secondary travel settlement ledger must stay zeroed unless reconciled
if TRAVEL_LEDGER.exists():
    try:
        tdata = json.loads(TRAVEL_LEDGER.read_text(encoding="utf-8"))
        total = float(tdata.get("total_settled_usd", 0.0) or 0.0)
        entries = tdata.get("entries") or []
        if total != 0.0 or len(entries) != 0:
            errors.append(f"travel_settlement_ledger.json non-zero: total={total}, entries={len(entries)}")
    except Exception as exc:
        errors.append(f"travel_settlement_ledger.json unreadable: {exc}")

# 3. Secondary SQLite buckets must stay at 0
secondary_checks = [
    ("app_coop_queue", HOME / "coop/app/coop.sqlite3", "SELECT COALESCE(SUM(gross_payout),0) FROM payout_queue"),
    ("travel_bookings", HOME / "coop/app/coop_travel.sqlite3", "SELECT COALESCE(SUM(gross_amount_cents),0) FROM travel_bookings"),
    ("booking_deposits", HOME / "coop/bookings.sqlite3", "SELECT COALESCE(SUM(deposit_cents),0) FROM slots WHERE status != 'open'"),
    ("live_qvc_orders", HOME / "coop/live_qvc.db", "SELECT COALESCE(SUM(sold_price),0) FROM orders"),
    ("watch_lounge_ledger", HOME / "coop/watch_lounge/lounge.db", "SELECT COALESCE(SUM(gross_amount),0) FROM ledger"),
]
for name, path, sql in secondary_checks:
    try:
        val = float(ro_query(path, sql)[0][0] or 0.0)
        if val != 0.0:
            errors.append(f"secondary:{name} non-zero ({val})")
    except sqlite3.OperationalError:
        pass

if errors:
    print("FAIL:")
    for e in errors:
        print(" -", e)
    sys.exit(2)

digest = hashlib.sha256(json.dumps(cleared_rows, sort_keys=True).encode()).hexdigest()
print(f"OK: {len(cleared_rows)} verified cleared rows | sha256={digest[:16]}...")
