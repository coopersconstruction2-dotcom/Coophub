import sqlite3
from pathlib import Path

BASE = Path("/data/data/com.termux/files/home/coop")

def q(db_path: Path, sql: str):
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    return conn.execute(sql).fetchall()

print("=== COOP DAILY PAY & STATUS ROLLUP ===")

reqs = q(BASE / "coop.sqlite3", "SELECT ref_code, rail, recipient_label, net_payout, status, tx_ref FROM payment_requests")
awaiting_req = sum(float(r[3] or 0) for r in reqs if r[4] == "awaiting_payment")
print(f"payment_requests: {len(reqs)} rows | awaiting_payment total = ${awaiting_req:.2f}")
for r in reqs:
    print(f"  - {r[0]} | {r[1]} | {r[2]} | ${float(r[3] or 0):.2f} | status={r[4]} | tx={r[5]}")

pqueue = q(BASE / "coop.sqlite3", "SELECT cashout_ref, destination, net_payout, status, verification_status FROM payout_queue")
awaiting_q = sum(float(r[2] or 0) for r in pqueue if r[3] == "awaiting_payment")
print(f"\npayout_queue: {len(pqueue)} rows | awaiting_payment total = ${awaiting_q:.2f}")
for r in pqueue:
    print(f"  - {r[0]} | dest={r[1]} | ${float(r[2] or 0):.2f} | status={r[3]} | verify={r[4]}")

orders = q(BASE / "live_qvc.db", "SELECT id, buyer_name, sold_price, status, created_at FROM orders")
test_orders = sum(float(r[2] or 0) for r in orders if str(r[3]).startswith("test") or "test" in str(r[1]).lower())
print(f"\nlive_qvc.db orders: {len(orders)} rows | test/unverified total = ${test_orders:.2f}")
for r in orders:
    print(f"  - #{r[0]} {r[1]} | ${float(r[2] or 0):.2f} | status={r[3]} | {r[4]}")

ledger = q(BASE / "watch_lounge/lounge.db", "SELECT id, label, gross_amount, split_pct, settled, created_at FROM ledger")
lounge_gross = sum(float(r[2] or 0) for r in ledger)
print(f"\nwatch_lounge ledger: {len(ledger)} rows | raw gross sum = ${lounge_gross:.2f} (verify bank/Cash App clearance separately)")
for r in ledger:
    print(f"  - #{r[0]} {r[1]} | gross=${float(r[2] or 0):.2f} | split={r[3]}% | settled_flag={r[4]} | {r[5]}")
