import sys
from pathlib import Path

backup_dir = Path("/data/data/com.termux/files/home/coop/output/backups")
keep = 5

if len(sys.argv) > 1:
    try:
        keep = max(1, int(sys.argv[1]))
    except ValueError:
        raise SystemExit("Usage: python3 prune_backups.py [keep_count]")

if not backup_dir.exists():
    print("No backups directory found.")
    sys.exit(0)

backups = sorted(backup_dir.glob("real_earnings_*.sqlite3"))
to_delete = backups[:-keep] if len(backups) > keep else []

for path in to_delete:
    path.unlink()
    print("Removed old backup:", path.name)

print(f"Kept {min(len(backups), keep)} backup(s) in {backup_dir}")
