import json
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
        CREATE TABLE IF NOT EXISTS shortlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            expected_payout REAL DEFAULT 0.0,
            category TEXT DEFAULT 'general',
            notes TEXT DEFAULT '',
            status TEXT DEFAULT 'new',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


def list_shortlist(conn: sqlite3.Connection, status: str | None = None) -> None:
    if status:
        rows = conn.execute(
            "SELECT id, platform, title, url, expected_payout, category, status FROM shortlist WHERE status = ? ORDER BY expected_payout DESC, id DESC",
            (status.strip(),),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, platform, title, url, expected_payout, category, status FROM shortlist ORDER BY expected_payout DESC, id DESC"
        ).fetchall()

    print(f"Shortlist count: {len(rows)}")
    for r in rows:
        print(dict(zip(["id", "platform", "title", "url", "expected_payout", "category", "status"], r)))


def ingest_json_file(conn: sqlite3.Connection, json_path: str) -> None:
    p = pathlib.Path(json_path).expanduser()
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Input JSON must be a list of opportunity objects")

    added = 0
    blocked = 0
    skipped_dups = 0

    for item in data:
        platform = str(item.get("platform", "")).strip()
        title = str(item.get("title", "")).strip()
        url = str(item.get("url", "")).strip()
        payout = float(item.get("expected_payout", 0.0) or 0.0)
        category = str(item.get("category", "general")).strip()
        notes = str(item.get("notes", "")).strip()

        ok, reason = is_real_opportunity(title, url, payout)
        if not ok:
            blocked += 1
            print(f"Blocked [{title or 'untitled'}]: {reason}")
            continue

        cur = conn.execute(
            """
            INSERT OR IGNORE INTO shortlist (
                platform, title, url, expected_payout, category, notes, status
            ) VALUES (?, ?, ?, ?, ?, ?, 'new')
            """,
            (platform or "Unknown", title, url, payout, category, notes),
        )
        if cur.rowcount > 0:
            added += 1
        else:
            skipped_dups += 1

    conn.commit()
    print(f"Ingest complete -> added: {added}, blocked_fake: {blocked}, duplicates_skipped: {skipped_dups}")


def promote_to_tracker(conn: sqlite3.Connection, shortlist_id: int, payout_method: str = "") -> None:
    row = conn.execute(
        "SELECT id, platform, title, url, expected_payout, notes FROM shortlist WHERE id = ?",
        (int(shortlist_id),),
    ).fetchone()
    if not row:
        raise ValueError(f"Shortlist id={shortlist_id} not found")

    _, platform, title, url, payout, notes = row
    ok, reason = is_real_opportunity(title, url, payout)
    if not ok:
        raise ValueError(f"Cannot promote blocked item: {reason}")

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
    conn.execute(
        """
        INSERT INTO opportunities (
            platform, title, url, expected_payout, actual_paid, status, payout_method, notes
        ) VALUES (?, ?, ?, ?, 0.0, 'applied', ?, ?)
        """,
        (platform, title, url, float(payout), payout_method.strip(), notes),
    )
    conn.execute("UPDATE shortlist SET status = 'applied' WHERE id = ?", (int(shortlist_id),))
    conn.commit()
    print(f"Promoted shortlist id={shortlist_id} into opportunities tracker with status='applied'")


def main() -> int:
    conn = get_conn()
    try:
        args = sys.argv[1:]
        if not args or args[0] == "list":
            list_shortlist(conn, args[1] if len(args) > 1 else None)
            return 0

        if args[0] == "ingest":
            if len(args) < 2:
                print("Usage: scout_shortlist.py ingest <path_to_json>")
                return 2
            ingest_json_file(conn, args[1])
            list_shortlist(conn, "new")
            return 0

        if args[0] == "promote":
            if len(args) < 2:
                print("Usage: scout_shortlist.py promote <shortlist_id> [payout_method]")
                return 2
            promote_to_tracker(conn, int(args[1]), args[2] if len(args) > 2 else "")
            return 0

        print(f"Unknown command: {args[0]}")
        return 2
    except (ValueError, json.JSONDecodeError, FileNotFoundError) as exc:
        print(exc)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
