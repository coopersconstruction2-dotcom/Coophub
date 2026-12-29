import os, pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from real_only_guard import is_real_opportunity

db_path = pathlib.Path(os.environ.get("COOP_EARNINGS_DB", str(pathlib.Path.home() / "coop/output/real_earnings.sqlite3"))).expanduser()
db_path.parent.mkdir(parents=True, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT DEFAULT '',
            expected_payout REAL DEFAULT 0.0,
            actual_paid REAL DEFAULT 0.0,
            status TEXT DEFAULT 'applied',
            payout_method TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


def list_opportunities(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT id, platform, title, status, expected_payout, actual_paid FROM opportunities ORDER BY id DESC"
    ).fetchall()
    print(f"Real opportunities count: {len(rows)}")
    for r in rows:
        print(dict(zip(["id", "platform", "title", "status", "expected_payout", "actual_paid"], r)))


def summary_opportunities(conn: sqlite3.Connection) -> None:
    total_count, total_expected, total_paid = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(expected_payout), 0.0), COALESCE(SUM(actual_paid), 0.0) FROM opportunities"
    ).fetchone()
    paid_count, paid_sum = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(actual_paid), 0.0) FROM opportunities WHERE actual_paid > 0"
    ).fetchone()
    print(f"Total real opportunities: {total_count}")
    print(f"Total expected payout: ${total_expected:.2f}")
    print(f"Paid entries: {paid_count} | Total actual paid: ${paid_sum:.2f} (all rows sum: ${total_paid:.2f})")


def add_opportunity(
    conn: sqlite3.Connection,
    platform: str,
    title: str,
    url: str,
    expected_payout: float,
    payout_method: str = "",
    status: str = "applied",
    notes: str = "",
) -> int:
    ok, reason = is_real_opportunity(title, url, expected_payout)
    if not ok:
        raise ValueError(f"Blocked non-real opportunity: {reason}")

    cur = conn.execute(
        """
        INSERT INTO opportunities (
            platform, title, url, expected_payout, actual_paid, status, payout_method, notes
        ) VALUES (?, ?, ?, ?, 0.0, ?, ?, ?)
        """,
        (platform.strip(), title.strip(), url.strip(), float(expected_payout), status.strip(), payout_method.strip(), notes.strip()),
    )
    conn.commit()
    return int(cur.lastrowid)


def update_opportunity(
    conn: sqlite3.Connection,
    opp_id: int,
    status: str,
    actual_paid: float,
    notes: str | None = None,
) -> None:
    paid_val = float(actual_paid)
    if paid_val < 0:
        raise ValueError("actual_paid cannot be negative")

    existing = conn.execute("SELECT id FROM opportunities WHERE id = ?", (int(opp_id),)).fetchone()
    if not existing:
        raise ValueError(f"Opportunity id={opp_id} not found")

    if notes is not None:
        conn.execute(
            """
            UPDATE opportunities
            SET status = ?, actual_paid = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (status.strip(), paid_val, notes.strip(), int(opp_id)),
        )
    else:
        conn.execute(
            """
            UPDATE opportunities
            SET status = ?, actual_paid = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (status.strip(), paid_val, int(opp_id)),
        )
    conn.commit()


def main() -> int:
    conn = get_conn()
    try:
        args = sys.argv[1:]
        if not args or args[0] == "list":
            list_opportunities(conn)
            return 0

        if args[0] == "summary":
            summary_opportunities(conn)
            return 0

        if args[0] == "add":
            if len(args) < 5:
                print("Usage: track_opportunities.py add <platform> <title> <url> <expected_payout> [payout_method] [status] [notes]")
                return 2
            row_id = add_opportunity(
                conn,
                platform=args[1],
                title=args[2],
                url=args[3],
                expected_payout=float(args[4]),
                payout_method=args[5] if len(args) > 5 else "",
                status=args[6] if len(args) > 6 else "applied",
                notes=args[7] if len(args) > 7 else "",
            )
            print(f"Added real opportunity id={row_id}")
            list_opportunities(conn)
            return 0

        if args[0] == "update":
            if len(args) < 4:
                print("Usage: track_opportunities.py update <id> <status> <actual_paid> [notes]")
                return 2
            update_opportunity(
                conn,
                opp_id=int(args[1]),
                status=args[2],
                actual_paid=float(args[3]),
                notes=args[4] if len(args) > 4 else None,
            )
            print(f"Updated opportunity id={args[1]}")
            list_opportunities(conn)
            return 0

        print(f"Unknown command: {args[0]}")
        return 2
    except ValueError as exc:
        print(exc)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
