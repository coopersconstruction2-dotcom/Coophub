import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/paid_work.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS paid_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            source TEXT DEFAULT '',
            status TEXT DEFAULT 'open',
            payout REAL DEFAULT 0.0,
            notes TEXT DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def add_item(title: str, source: str = "", payout: float = 0.0, notes: str = "") -> int:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO paid_items (title, source, status, payout, notes, updated_at)
            VALUES (?, ?, 'open', ?, ?, ?)
            """,
            (title, source, payout, notes, now),
        )
        return cur.lastrowid


def set_status(item_id: int, status: str, payout: float | None = None) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        if payout is not None:
            conn.execute(
                "UPDATE paid_items SET status = ?, payout = ?, updated_at = ? WHERE id = ?",
                (status, payout, now, item_id),
            )
        else:
            conn.execute(
                "UPDATE paid_items SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, item_id),
            )


def list_items() -> None:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, source, status, payout, notes FROM paid_items ORDER BY id DESC"
        ).fetchall()
        total_paid = conn.execute(
            "SELECT COALESCE(SUM(payout), 0.0) FROM paid_items WHERE status = 'paid'"
        ).fetchone()[0]
    if not rows:
        print("No paid items logged yet.")
        return
    for r in rows:
        print(f"[{r[0]}] ({r[3]}) {r[1]} | source={r[2] or '-'} | ${r[4]:.2f} | {r[5]}")
    print(f"Total paid: ${total_paid:.2f}")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "list":
        list_items()
    elif args[0] == "add" and len(args) >= 2:
        title = args[1]
        source = args[2] if len(args) >= 3 else ""
        payout = float(args[3]) if len(args) >= 4 else 0.0
        notes = " ".join(args[4:]) if len(args) >= 5 else ""
        item_id = add_item(title, source, payout, notes)
        print(f"Added item #{item_id}: {title}")
    elif args[0] == "status" and len(args) >= 3:
        item_id = int(args[1])
        status = args[2]
        payout = float(args[3]) if len(args) >= 4 else None
        set_status(item_id, status, payout)
        print(f"Updated item #{item_id} -> {status}")
    else:
        print("Usage:")
        print("  python3 ~/coop/paid_work.py add \"Title\" \"Source\" 15.00 \"Notes\"")
        print("  python3 ~/coop/paid_work.py status <id> <open|applied|completed|paid> [payout]")
        print("  python3 ~/coop/paid_work.py list")


if __name__ == "__main__":
    main()
