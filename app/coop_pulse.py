import sqlite3
from pathlib import Path

db_path = Path("/data/data/com.termux/files/home/coop/output/real_earnings.sqlite3")
backup_dir = Path("/data/data/com.termux/files/home/coop/output/backups")

if not db_path.exists():
    raise SystemExit(f"Database not found: {db_path}")

conn = sqlite3.connect(db_path)

opp_rows = conn.execute(
    "SELECT id, platform, title, expected_payout, actual_paid, status FROM opportunities ORDER BY id"
).fetchall()

snippet_count = conn.execute("SELECT COUNT(*) FROM app_answers").fetchone()[0]
conn.close()

backups = sorted(backup_dir.glob("real_earnings_*.sqlite3"))
latest_backup = backups[-1].name if backups else "none"

print("=== COOP QUICK PULSE ===")
print(f"Saved snippets : {snippet_count}")
print(f"Latest backup  : {latest_backup}")
print("Opportunities  :")
for r in opp_rows:
    print(f"  - #{r[0]} [{r[5]}] {r[1]} | {r[2]} | exp=${r[3]:.2f} paid=${r[4]:.2f}")
