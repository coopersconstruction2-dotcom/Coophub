import os
import pathlib
import sqlite3
import sys

db_path = pathlib.Path(
    os.environ.get("COOP_CLEAN_DB", str(pathlib.Path.home() / "coop/output/real_clean.sqlite3"))
)
out_path = pathlib.Path.home() / "coop/output/bounty_bid_ready.txt"

if not db_path.is_file():
    print(f"SKIP/MISSING: database not found at {db_path}", file=sys.stderr)
    sys.exit(1)

out_path.parent.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(str(db_path))
try:
    cnt = conn.execute("SELECT COUNT(*) FROM clean_records").fetchone()[0]
finally:
    conn.close()

out_path.write_text(
    f"opp=0fb49e080b597fb7 target=https://trybounty.ai/post clean_records={cnt}\n",
    encoding="utf-8",
)
print(out_path.read_text(encoding="utf-8").strip())
