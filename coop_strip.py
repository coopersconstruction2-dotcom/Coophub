import sqlite3, subprocess, sys
from pathlib import Path

DB_PATH = Path.home() / "coop_work_ledger.db"
PREP_SCRIPT = Path.home() / "coop" / "prep_app_packet.py"

def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    with sqlite3.connect(str(DB_PATH), timeout=5) as conn:
        rows = conn.execute(
            "SELECT id, title FROM opportunities WHERE COALESCE(draft_output, '') = '' ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    if not rows:
        print("Strip complete: 0 undrafted items remaining.")
        return
    for opp_id, title in rows:
        print(f"[strip] Preparing #{opp_id}: {title}")
        subprocess.run(["python3", str(PREP_SCRIPT), str(opp_id)], check=False)
    print(f"Strip complete: processed {len(rows)} item(s).")

if __name__ == "__main__":
    main()
