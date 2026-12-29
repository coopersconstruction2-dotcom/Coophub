import sqlite3
import sys
from pathlib import Path

db = Path("/data/data/com.termux/files/home/coop/output/real_earnings.sqlite3")
conn = sqlite3.connect(db)

if len(sys.argv) > 1:
    target_key = sys.argv[1]
    rows = conn.execute(
        "SELECT field_key, answer_text FROM app_answers WHERE field_key = ?",
        (target_key,),
    ).fetchall()
else:
    target_key = None
    rows = conn.execute(
        "SELECT field_key, answer_text FROM app_answers ORDER BY field_key"
    ).fetchall()

conn.close()

if not rows:
    if target_key:
        print(f"No snippet found for key: {target_key}")
    else:
        print("No snippets found in app_answers.")
    sys.exit(1)

for key, val in rows:
    print(f"=== {key} ===\n{val}\n")
