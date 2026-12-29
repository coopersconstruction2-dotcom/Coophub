#!/usr/bin/env python3
"""Apply ordered SQL migrations under migrations/ with tracking."""

import argparse
import hashlib
import sqlite3
from pathlib import Path


def ensure_tracking_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
          filename TEXT PRIMARY KEY,
          sha256 TEXT NOT NULL,
          applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        """
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SQLite migrations for Coop.")
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    parser.add_argument("--migrations-dir", type=Path, default=Path("migrations"))
    parser.add_argument("--status", action="store_true", help="List applied/pending migrations.")
    args = parser.parse_args()

    files = sorted(args.migrations_dir.glob("*.sql")) if args.migrations_dir.exists() else []

    conn = sqlite3.connect(args.db)
    try:
        ensure_tracking_table(conn)
        applied = {
            row[0]: row[1]
            for row in conn.execute("SELECT filename, sha256 FROM schema_migrations").fetchall()
        }

        if args.status:
            for path in files:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                prev = applied.get(path.name)
                if not prev:
                    state = "PENDING"
                elif prev == digest:
                    state = "APPLIED"
                else:
                    state = "DRIFTED"
                print(f"{state:8} {path.name}")
            return

        for path in files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            prev = applied.get(path.name)
            if prev == digest:
                print(f"[SKIP] {path.name}")
                continue
            if prev and prev != digest:
                raise SystemExit(f"Checksum drift detected in {path.name}; create a new migration file.")

            sql = path.read_text(encoding="utf-8")
            conn.executescript(sql)
            ensure_tracking_table(conn)
            conn.execute(
                "INSERT OR REPLACE INTO schema_migrations (filename, sha256) VALUES (?, ?)",
                (path.name, digest),
            )
            conn.commit()
            print(f"[APPLIED] {path.name}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
