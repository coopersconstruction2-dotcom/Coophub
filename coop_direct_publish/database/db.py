import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB_PATH = ROOT / CONFIG["database"]


def connect(db_path: Path = DB_PATH, *, wal: bool = True, timeout: float = 5.0) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=timeout)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute(f"PRAGMA busy_timeout = {int(timeout * 1000)};")
    if wal:
        conn.execute("PRAGMA journal_mode = WAL;")
    return conn
