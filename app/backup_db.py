import sqlite3
from datetime import datetime, timezone
from pathlib import Path

src_path = Path("/data/data/com.termux/files/home/coop/output/real_earnings.sqlite3")
backup_dir = Path("/data/data/com.termux/files/home/coop/output/backups")
backup_dir.mkdir(parents=True, exist_ok=True)

if not src_path.exists():
    raise SystemExit(f"Database not found: {src_path}")

stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
dst_path = backup_dir / f"real_earnings_{stamp}.sqlite3"

src = sqlite3.connect(src_path)
dst = sqlite3.connect(dst_path)
with dst:
    src.backup(dst)
dst.close()
src.close()

print("Backup created:", dst_path)
