import os
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from real_only_guard import is_real_opportunity

DB_PATH = pathlib.Path(
    os.environ.get("COOP_EARNINGS_DB", str(pathlib.Path.home() / "coop/output/real_earnings.sqlite3"))
)


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def list_opps():
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, platform, title, status, expected_payout, actual_paid FROM opportunities ORDER BY id DESC"
        ).fetchall()
        for r in rows:
            print(dict(r))


def add_opp(platform, title, expected_payout=0.0, url="", status="applied", payout_method="", notes=""):
    ok, reason = is_real_opportunity(title, url, float(expected_payout))
    if not ok:
        raise ValueError(f"Blocked by real_only_guard: {reason}")
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO opportunities (
                platform, title, url, expected_payout, actual_paid,
                status, payout_method, notes, updated_at
            ) VALUES (?, ?, ?, ?, 0.0, ?, ?, ?, datetime('now'))
            """,
            (platform, title, url, float(expected_payout), status, payout_method, notes),
        )
        conn.commit()
        print("Added id:", cur.lastrowid)


def update_opp(opp_id, title, expected_payout, url="", status="applied", payout_method="PayPal"):
    ok, reason = is_real_opportunity(title, url, float(expected_payout))
    if not ok:
        raise ValueError(f"Blocked by real_only_guard: {reason}")
    with connect() as conn:
        conn.execute(
            """
            UPDATE opportunities
            SET title = ?, expected_payout = ?, url = ?, status = ?, payout_method = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (title, float(expected_payout), url, status, payout_method, int(opp_id)),
        )
        conn.commit()
        print("Updated id:", opp_id)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    try:
        if cmd == "list":
            list_opps()
        elif cmd == "add" and len(sys.argv) >= 4:
            add_opp(
                sys.argv[2],
                sys.argv[3],
                sys.argv[4] if len(sys.argv) > 4 else 0.0,
                sys.argv[5] if len(sys.argv) > 5 else "",
                sys.argv[6] if len(sys.argv) > 6 else "applied",
                sys.argv[7] if len(sys.argv) > 7 else "",
                sys.argv[8] if len(sys.argv) > 8 else "",
            )
        elif cmd == "update" and len(sys.argv) >= 5:
            update_opp(
                sys.argv[2],
                sys.argv[3],
                sys.argv[4],
                sys.argv[5] if len(sys.argv) > 5 else "",
                sys.argv[6] if len(sys.argv) > 6 else "applied",
                sys.argv[7] if len(sys.argv) > 7 else "PayPal",
            )
        else:
            print("Usage: opp_cli.py [list | add <platform> <title> [expected] [url] [status] [method] [notes] | update <id> <title> <expected> [url] [status] [method]]")
            sys.exit(2)
    except ValueError as exc:
        print(exc)
        sys.exit(1)
