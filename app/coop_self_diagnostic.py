#!/usr/bin/env python3
"""Lightweight read-only Coop diagnostic. Never launches the full test suite."""
import ast
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CORE_SCRIPTS = (
    "coop_control.py",
    "coop_tasks.py",
    "coop_background.py",
    "coop_worker.py",
    "coop_self_diagnostic.py",
)

OPTIONAL_MODULES = (
    "coop.py",
    "coop_learning.py",
    "rank_opportunities.py",
    "coop_ai_adapter.py",
    "start_coop.py",
    "coop_browser.py",
    "coop_browser_control.py",
    "coop_gig_tracker.py",
    "coop_gig_discovery.py",
    "coop_android_health_job.sh",
    "tasker/coop_android_bridge.sh",
)

def main():
    errors = 0
    print("COOP LIGHTWEIGHT SELF-DIAGNOSTIC")
    print("Mode: read-only checks; full test suite is NOT launched")
    print(f"Project: {ROOT}")

    print("\n=== Core files & Python syntax checks ===")
    for name in CORE_SCRIPTS:
        path = ROOT / name
        if not path.is_file():
            errors += 1
            print(f"MISSING (REQUIRED): {name}")
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=name)
            print(f"OK: {name}")
        except Exception as exc:
            errors += 1
            print(f"ERROR: {name}: {type(exc).__name__}: {exc}")

    print("\n=== Optional files (info only) ===")
    for name in OPTIONAL_MODULES:
        path = ROOT / name
        if not path.is_file():
            print(f"OPTIONAL / NOT PRESENT: {name}")
            continue
        if name.endswith(".py"):
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=name)
                print(f"PRESENT (SYNTAX OK): {name}")
            except Exception as exc:
                errors += 1
                print(f"ERROR in optional {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"PRESENT: {name}")

    print("\n=== Database integrity (read-only) ===")
    for name in ("coop.sqlite3", "coop_worker.sqlite3", "coop_background.sqlite3"):
        path = ROOT / name
        if not path.is_file():
            print(f"NOT PRESENT: {name}")
            continue
        try:
            uri = path.resolve().as_uri() + "?mode=ro"
            con = sqlite3.connect(uri, uri=True, timeout=3)
            result = con.execute("PRAGMA quick_check").fetchone()
            con.close()
            value = result[0] if result else "NO RESULT"
            print(f"{'OK' if value == 'ok' else 'ERROR'}: {name}: {value}")
            if value != "ok":
                errors += 1
        except Exception as exc:
            errors += 1
            print(f"ERROR: {name}: {type(exc).__name__}: {exc}")

    print("\n=== Private key check (info only) ===")
    key = ROOT / "private" / "worker.key"
    if key.is_file():
        mode = key.stat().st_mode & 0o777
        print(f"PRESENT: private/worker.key (permissions {mode:04o})")
        if mode & 0o077:
            print("WARNING: key permissions allow group/other access")
    else:
        print("OPTIONAL / NOT PRESENT: private/worker.key")

    print("\n=== Background evidence ===")
    for name in ("logs/background.log", "logs/background.jsonl",
                 "logs/android_job.log", "logs/background.pid",
                 "logs/tasker_install_blocker.txt"):
        path = ROOT / name
        print(f"{'PRESENT' if path.is_file() else 'NOT PRESENT'}: {name}")

    print("\n=== Result ===")
    if errors:
        print(f"CHECKS NEED ATTENTION: {errors} issue(s) found.")
        return 1
    print("LIGHTWEIGHT CHECKS PASSED.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
