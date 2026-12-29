from pathlib import Path
import os
import sqlite3
import subprocess


def main() -> None:
    print("=== COOP DOCTOR ===")
    if os.path.exists("coop_cli.py"):
        r = subprocess.run(["python3", "coop_cli.py"], capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
    conn = sqlite3.connect("coop.sqlite3")
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    print("SQLite integrity:", integrity)
    try:
        proposals = conn.execute(
            "SELECT status, COUNT(*), COALESCE(SUM(commission_cents),0) FROM partner_payout_proposals GROUP BY status"
        ).fetchall()
        print("Partner proposals:", proposals)
    except sqlite3.OperationalError:
        print("Partner proposals: table not initialized")
    hits = []
    for fn in sorted(Path(".").glob("*.py")):
        if fn.name == "coop_doctor.py":
            continue
        for i, line in enumerate(fn.read_text(encoding="utf-8").splitlines(), 1):
            if "0.0.0.0" in line:
                hits.append(f"{fn}:{i}: {line.strip()}")
    binds = "\n".join(hits)
    print("0.0.0.0 binds:", "NONE (OK)" if not binds else binds)


if __name__ == "__main__":
    main()
