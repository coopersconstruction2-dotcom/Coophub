import os, sqlite3, sys

db = os.environ.get("COOP_DB_PATH", os.path.expanduser("~/coop/coop.sqlite3"))
conn = sqlite3.connect(db)
conn.row_factory = sqlite3.Row

print("=== STATUS COUNTS ===")
for r in conn.execute("SELECT status, COUNT(*) AS n FROM payout_queue GROUP BY status ORDER BY status"):
    print(f"  {r['status']}: {r['n']}")

bad_settled = conn.execute(
    "SELECT id, status, cashout_ref FROM payout_queue WHERE status = 'settled' AND (cashout_ref IS NULL OR trim(cashout_ref) = '')"
).fetchall()
print(f"\n=== SETTLED MISSING cashout_ref: {len(bad_settled)} ===")
for r in bad_settled:
    print(" ", dict(r))

dupes = conn.execute(
    "SELECT idempotency_key, COUNT(*) AS n FROM payout_queue GROUP BY idempotency_key HAVING n > 1"
).fetchall()
print(f"\n=== DUPLICATE idempotency_key: {len(dupes)} ===")
for r in dupes:
    print(" ", dict(r))

sys.exit(1 if (bad_settled or dupes) else 0)
