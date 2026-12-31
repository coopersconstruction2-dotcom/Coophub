#!/usr/bin/env python3
"""Quick local status deck for Coop in Termux."""
import sqlite3
from pathlib import Path

HOME = Path.home()
APP_DIR = HOME / "coop" / "app"
EARNINGS_DB = HOME / "coop" / "output" / "real_earnings.sqlite3"
BG_DB = APP_DIR / "coop_background.sqlite3"

def get_opp_count() -> str:
    if not EARNINGS_DB.exists():
        return "no db yet"
    try:
        conn = sqlite3.connect(EARNINGS_DB)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "opportunities" in tables:
            cnt = conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]
            return f"{cnt} tracked"
        return f"tables: {', '.join(tables) or 'none'}"
    except Exception as exc:
        return f"check error ({exc})"
    finally:
        try:
            conn.close()
        except Exception:
            pass

def get_recent_jobs() -> list[str]:
    if not BG_DB.exists():
        return []
    try:
        conn = sqlite3.connect(BG_DB)
        rows = conn.execute(
            "SELECT name, enabled, last_exit_code, last_run FROM jobs ORDER BY name"
        ).fetchall()
        out = []
        for name, enabled, code_val, last_run in rows:
            status = "OFF" if not enabled else ("OK" if code_val == 0 else f"EXIT={code_val}")
            stamp = (last_run or "never")[:19]
            out.append(f"  - {name:<28} [{status:<7}] last: {stamp}")
        return out
    except Exception as exc:
        return [f"  - scheduler read error: {exc}"]
    finally:
        try:
            conn.close()
        except Exception:
            pass

def main() -> None:
    key_path = APP_DIR / "private" / "worker.key"
    key_status = "present (0600)" if key_path.exists() else "missing"
    print("=" * 48)
    print("  COOP RUNTIME DECK  |  Local-First / Termux")
    print("=" * 48)
    print(f"  Opportunities : {get_opp_count()}")
    print(f"  Worker Key    : {key_status}")
    jobs = get_recent_jobs()
    if jobs:
        print("  Jobs:")
        for line in jobs:
            print(line)
    print("=" * 48)

if __name__ == "__main__":
    main()
