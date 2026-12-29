import sqlite3
from pathlib import Path

BASE = Path("/data/data/com.termux/files/home/coop")

def q(db_path: Path, sql: str):
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    return conn.execute(sql).fetchall()

print("=== COOP DAILY PAY ACTION & CASH BOARD ===")

reqs = q(BASE / "coop.sqlite3", "SELECT ref_code, rail, recipient_label, net_payout, status, tx_ref FROM payment_requests")
awaiting_req = sum(float(r[3] or 0) for r in reqs if r[4] == "awaiting_payment")
settled_req = sum(float(r[3] or 0) for r in reqs if r[4] in ("settled", "cleared", "paid", "verified_paid"))

pqueue = q(BASE / "coop.sqlite3", "SELECT cashout_ref, destination, net_payout, status, verification_status FROM payout_queue")
awaiting_q = sum(float(r[2] or 0) for r in pqueue if r[3] == "awaiting_payment")
verified_q = sum(float(r[2] or 0) for r in pqueue if r[4] == "verified")

orders = q(BASE / "live_qvc.db", "SELECT id, buyer_name, sold_price, status, created_at FROM orders")
test_orders = sum(float(r[2] or 0) for r in orders if str(r[3]).startswith("test") or "test" in str(r[1]).lower())

ledger = q(BASE / "watch_lounge/lounge.db", "SELECT id, label, gross_amount, split_pct, settled, created_at FROM ledger")
lounge_gross = sum(float(r[2] or 0) for r in ledger)

print(f"\n1. VERIFIED CLEARED CASH (confirmed settled only): ${settled_req + verified_q:.2f}")
print("   (Rule: only cleared, verified funds count as settled; confirm Cash App / PayPal / eCheck balances externally)")

print(f"\n2. AWAITING PAYMENT PIPELINE: payment_requests=${awaiting_req:.2f} ({len(reqs)} rows) | payout_queue=${awaiting_q:.2f} ({len(pqueue)} rows)")
for r in reqs:
    print(f"   - [REQ] {r[0]} | rail={r[1]} | {r[2]} | ${float(r[3] or 0):.2f} | status={r[4]}")

print(f"\n3. QUARANTINED / NEEDS-CONFIRMATION ROWS:")
print(f"   - live_qvc.db test/unverified total: ${test_orders:.2f}")
for r in orders:
    print(f"   - [QVC #{r[0]}] {r[1]} | ${float(r[2] or 0):.2f} | status={r[3]} | {r[4]}")
print(f"   - watch_lounge ledger raw gross: ${lounge_gross:.2f} across {len(ledger)} split rows (check external clearance)")

print("\n4. TODAY'S DAILY PAY PUSH ACTIONS:")
print("   - Push pending payment requests ($800.00 total across Cash App / PayPal, led by LEAD-1138629 Urrly & OFFER-001)")
print("   - Verify any incoming Cash App / PayPal / eCheck receipt and record tx_ref / verification before marking settled")
print("   - Keep Netlify deploy (stalwart-narwhal-ed5417) and lounge/phone/tunnel processes aligned with real offers")
