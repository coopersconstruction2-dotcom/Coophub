import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

TASKS_JSON = Path("/data/data/com.termux/files/home/coop/external_test/Task-Tracker/tasks.json")
DB_PATH = Path.home() / ".coop" / "work_driver.sqlite3"


def make_key(source: str, title: str) -> str:
    raw = f"{source.strip().lower()}::{title.strip().lower()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely import pending Task-Tracker items into Coop work_orders.")
    parser.add_argument("--apply", action="store_true", help="Write new records into work_orders (otherwise dry-run).")
    args = parser.parse_args()

    if not TASKS_JSON.exists():
        print(f"Missing {TASKS_JSON}")
        return
    if not DB_PATH.exists():
        print(f"Missing {DB_PATH}")
        return

    raw_tasks = json.loads(TASKS_JSON.read_text(encoding="utf-8"))
    seen_keys: set[str] = set()
    candidates: list[dict] = []

    for item in raw_tasks:
        status = str(item.get("status", "")).strip().lower()
        title = str(item.get("description", "")).strip()
        if status != "pending" or not title:
            continue

        key = make_key("taskr", title)
        if key in seen_keys:
            print(f"[SKIP DUPLICATE IN BATCH] taskr#{item.get('id')} key={key} title={title!r}")
            continue
        seen_keys.add(key)
        candidates.append(
            {
                "source_id": item.get("id"),
                "title": title,
                "key": key,
                "created_at_src": item.get("createdAt", ""),
            }
        )

    conn = sqlite3.connect(DB_PATH)
    inserted = 0
    skipped_existing = 0
    ts = now_iso()

    for c in candidates:
        marker = f"taskr_key={c['key']}"
        existing = conn.execute(
            "SELECT id, status FROM work_orders WHERE platform = ? AND (title = ? OR evidence LIKE ?)",
            ("taskr", c["title"], f"%{marker}%"),
        ).fetchone()

        if existing:
            skipped_existing += 1
            print(f"[SKIP ALREADY IN DB] existing_id={existing[0]} status={existing[1]} key={c['key']}")
            continue

        details = f"Imported from Task-Tracker (source_id={c['source_id']}, createdAt={c['created_at_src']})"
        url = f"local://task-tracker/{c['source_id']}"
        evidence = f"{marker}; source=tasks.json"

        if args.apply:
            conn.execute(
                """
                INSERT INTO work_orders (
                    platform, title, url, details, rate,
                    payout_method, payout_timing, fees, eligibility,
                    terms_reviewed, status, evidence, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "taskr",
                    c["title"],
                    url,
                    details,
                    "",
                    "unknown",
                    "unknown",
                    "unknown",
                    "unknown",
                    0,
                    "candidate",
                    evidence,
                    ts,
                    ts,
                ),
            )
            inserted += 1
            print(f"[INSERTED] key={c['key']} title={c['title']!r}")
        else:
            print(f"[DRY-RUN WOULD INSERT] key={c['key']} title={c['title']!r}")

    if args.apply:
        conn.commit()
    conn.close()

    print(f"\nSummary -> mode={'APPLY' if args.apply else 'DRY-RUN'} | inserted={inserted} | skipped_existing={skipped_existing}")


if __name__ == "__main__":
    main()
