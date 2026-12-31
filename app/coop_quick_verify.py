#!/usr/bin/env python3
"""Lightweight local checks; deliberately does not run the unit-test suite."""
from pathlib import Path
import sqlite3
import stat
import sys

ROOT = Path(__file__).resolve().parent
failed = False

modules = (
    "coop.py", "coop_worker.py", "coop_learning.py",
    "rank_opportunities.py", "coop_ai_adapter.py", "start_coop.py",
    "coop_control.py", "coop_tasks.py", "coop_task_worker.py",
    "coop_dispatcher.py", "coop_background.py", "coop_quick_verify.py",
)
print("=== LIGHTWEIGHT SOURCE CHECK ===")
for name in modules:
    path = ROOT / name
    try:
        if not path.is_file():
            raise FileNotFoundError(name)
        compile(path.read_bytes(), str(path), "exec")
        print("PASS:", name)
    except Exception as exc:
        failed = True
        print("FAIL:", name, type(exc).__name__, str(exc))

print("=== DATABASE INTEGRITY ===")
for name in ("coop.sqlite3", "coop_background.sqlite3"):
    path = ROOT / name
    if not path.exists():
        print("SKIP:", name, "not present")
        continue
    try:
        con = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=3)
        result = con.execute("PRAGMA integrity_check").fetchone()[0]
        con.close()
        print(("PASS:" if result == "ok" else "FAIL:"), name, result)
        if result != "ok":
            failed = True
    except Exception as exc:
        failed = True
        print("FAIL:", name, type(exc).__name__, str(exc))

print("=== ENCRYPTION KEY PERMISSIONS ===")
key = ROOT / "private" / "worker.key"
if key.exists():
    mode = stat.S_IMODE(key.stat().st_mode)
    safe = (mode & 0o077) == 0
    print(("PASS:" if safe else "FAIL:"), oct(mode))
    if not safe:
        failed = True
else:
    print("ATTENTION: key file not found; no key changes made")

print("RESULT:", "ATTENTION_REQUIRED" if failed else "LIGHTWEIGHT_CHECKS_PASS")
sys.exit(2 if failed else 0)
