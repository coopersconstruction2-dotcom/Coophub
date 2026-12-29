#!/usr/bin/env python3
import csv, json, sqlite3, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "lounge.db"
CSV_PATH = BASE_DIR / "lounge_rotation_catalog.csv"
STATUS_PATH = BASE_DIR / "lounge_rotation_status.json"

conn = sqlite3.connect(DB_PATH)
now = datetime.now(timezone.utc)
now_iso = now.isoformat()

if len(sys.argv) > 1 and sys.argv[1] == "import":
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else CSV_PATH
    with target.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            conn.execute("""
                INSERT INTO catalog_rotation
                (id, title, category, creator_split_pct, rights_status, territory, status, start_at, end_at, watch_url, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title, category=excluded.category,
                    creator_split_pct=excluded.creator_split_pct, rights_status=excluded.rights_status,
                    territory=excluded.territory, status=excluded.status,
                    start_at=excluded.start_at, end_at=excluded.end_at,
                    watch_url=excluded.watch_url, updated_at=excluded.updated_at
            """, (
                int(row["id"]), row["title"].strip(), row["category"].strip(),
                float(row.get("creator_split_pct", 0.0) or 0.0),
                row.get("rights_status", "original").strip(),
                row.get("territory", "worldwide").strip(),
                row.get("status", "upcoming").strip(),
                row["start_at"].strip(), row["end_at"].strip(),
                row.get("watch_url", "").strip(), now_iso
            ))
    conn.commit()

rows = conn.execute("SELECT id, status, start_at, end_at FROM catalog_rotation").fetchall()
for tid, status, start_s, end_s in rows:
    s_dt = datetime.fromisoformat(start_s.replace("Z", "+00:00"))
    e_dt = datetime.fromisoformat(end_s.replace("Z", "+00:00"))
    new_status = "archived" if now >= e_dt else ("active" if s_dt <= now < e_dt else "upcoming")
    if new_status != status:
        conn.execute("UPDATE catalog_rotation SET status = ?, updated_at = ? WHERE id = ?", (new_status, now_iso, tid))
conn.commit()

active_rows = conn.execute("""
    SELECT id, title, category, creator_split_pct, rights_status, territory, status, start_at, end_at, watch_url
    FROM catalog_rotation WHERE status = 'active' ORDER BY start_at DESC, id DESC
""").fetchall()

all_rows = conn.execute("SELECT id, title, category, creator_split_pct, rights_status, territory, status, start_at, end_at, watch_url FROM catalog_rotation ORDER BY start_at DESC, id DESC").fetchall()
with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "title", "category", "creator_split_pct", "rights_status", "territory", "status", "start_at", "end_at", "watch_url"])
    w.writerows(all_rows)

summary = {
    "checked_at_utc": now_iso,
    "sort_mode": "newest_first",
    "total_titles": len(all_rows),
    "active_count": sum(1 for r in all_rows if r[6] == "active"),
    "upcoming_count": sum(1 for r in all_rows if r[6] == "upcoming"),
    "archived_count": sum(1 for r in all_rows if r[6] == "archived"),
    "active_lineup": [
        {
            "id": r[0], "title": r[1], "category": r[2],
            "is_new": (now - datetime.fromisoformat(r[7].replace("Z", "+00:00"))).total_seconds() <= 7 * 86400,
            "start_at": r[7], "end_at": r[8], "watch_url": r[9]
        }
        for r in active_rows
    ]
}
STATUS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
conn.close()
