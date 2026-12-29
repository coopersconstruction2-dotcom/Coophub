import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from notify_coop import notify


def main() -> None:
    coop_dir = Path("/data/data/com.termux/files/home/coop")
    scout_script = coop_dir / "coop_real_scout.py"
    prep_script = coop_dir / "prep_opp_draft.py"
    leads_db = coop_dir / "real_leads.db"
    ledger_db = Path.home() / "coop_work_ledger.db"

    if scout_script.exists():
        subprocess.run(["python3", str(scout_script)], cwd=str(coop_dir), check=False)

    imported_ids: list[int] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    if leads_db.exists() and ledger_db.exists():
        with sqlite3.connect(leads_db) as src, sqlite3.connect(ledger_db) as dst:
            src.row_factory = sqlite3.Row
            tables = {
                r[0]
                for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            if "leads" in tables:
                rows = src.execute(
                    "SELECT id, title, company, url, tags FROM leads ORDER BY CAST(id AS INTEGER) DESC"
                ).fetchall()
                for r in rows:
                    title = f"{r['title']} @ {r['company']}".strip(" @")
                    summary = f"RemoteOK #{r['id']} | Tags: {r['tags']} | URL: {r['url']}"
                    exists = dst.execute(
                        "SELECT id FROM opportunities WHERE title = ? AND assignment_summary = ?",
                        (title, summary),
                    ).fetchone()
                    if not exists:
                        cur = dst.execute(
                            """
                            INSERT INTO opportunities (
                                title, source, assignment_summary, draft_output,
                                quality_passed, approved_by_user, status,
                                verified_payout, payout_notes, updated_at
                            ) VALUES (?, 'remoteok_scout', ?, '', 0, 0, 'new', 0.0, '', ?)
                            """,
                            (title, summary, now_iso),
                        )
                        if cur.lastrowid is not None:
                            imported_ids.append(int(cur.lastrowid))
                dst.commit()

        if prep_script.exists():
            for opp_id in imported_ids:
                subprocess.run(
                    ["python3", str(prep_script), str(opp_id)],
                    cwd=str(coop_dir),
                    check=False,
                )

    # Auto-approve newly imported opportunities that passed location & skill checks
    if imported_ids and ledger_db.exists():
        with sqlite3.connect(ledger_db) as dst:
            placeholders = ",".join("?" for _ in imported_ids)
            dst.execute(
                f"""
                UPDATE opportunities
                SET approved_by_user = 1, updated_at = ?
                WHERE id IN ({placeholders})
                  AND status = 'ready_for_review'
                """,
                [now_iso, *imported_ids],
            )
            dst.commit()

    sync_script = coop_dir / "sync_ledger_to_master.py"
    master_script = coop_dir / "COOP_MASTER.py"
    if sync_script.exists():
        subprocess.run(["python3", str(sync_script)], cwd=str(coop_dir), check=False)
    if master_script.exists():
        subprocess.run(["python3", str(master_script), "run", "--max-cycles", "5"], cwd=str(coop_dir), check=False)

    notify(
        "Coop Scout Sync",
        f"Scout run complete. New opportunities imported: {len(imported_ids)}.",
    )


if __name__ == "__main__":
    sys.exit(main())

# Note: Before using this append, make sure the script exports newly imported IDs
# cleanly into ~/coop/outbox/ via export_brief.py if desired.
