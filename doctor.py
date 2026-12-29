#!/usr/bin/env python3
"""Verify Coop local build integrity: DB schema, triggers, configs, and scripts."""

import argparse
import json
import py_compile
import sqlite3
import sys
from pathlib import Path

REQUIRED_TABLES = {"tenants", "ledger_entries"}
REQUIRED_TRIGGERS = {
    "trg_require_settlement_ref",
    "trg_require_settlement_ref_insert",
}
SCRIPTS = [
    "clone_tenant.py",
    "ingest_payout.py",
    "reconcile.py",
    "receipt.py",
    "doctor.py",
    "migrate.py",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Coop build checks.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    args = parser.parse_args()

    failures: list[str] = []

    # 1. Compile check scripts
    for name in SCRIPTS:
        path = args.root / name
        if not path.exists():
            failures.append(f"missing script: {name}")
            continue
        try:
            py_compile.compile(str(path), doraise=True)
            print(f"[OK] compile {name}")
        except py_compile.PyCompileError as exc:
            failures.append(f"compile failed {name}: {exc}")

    # 2. SQLite integrity, tables, and triggers
    db_path = args.root / args.db if not args.db.is_absolute() else args.db
    if not db_path.exists():
        failures.append(f"missing db: {db_path}")
    else:
        conn = sqlite3.connect(db_path)
        try:
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            if integrity != "ok":
                failures.append(f"db integrity_check={integrity}")
            else:
                print("[OK] sqlite integrity_check")

            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            missing_tables = sorted(REQUIRED_TABLES - tables)
            if missing_tables:
                failures.append(f"missing tables: {', '.join(missing_tables)}")
            else:
                print("[OK] required tables")

            triggers = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='ledger_entries'"
                ).fetchall()
            }
            missing_triggers = sorted(REQUIRED_TRIGGERS - triggers)
            if missing_triggers:
                failures.append(f"missing triggers: {', '.join(missing_triggers)}")
            else:
                print("[OK] required triggers")
        finally:
            conn.close()

    # 3. Validate tenant JSON configs
    tenants_dir = args.root / "tenants"
    configs = sorted(tenants_dir.glob("*.json")) if tenants_dir.exists() else []
    if not configs:
        failures.append("no tenant configs found in tenants/")
    for cfg in configs:
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
            if "tenant_id" not in data:
                failures.append(f"invalid config (missing tenant_id): {cfg.name}")
            else:
                print(f"[OK] config {cfg.name}")
        except Exception as exc:
            failures.append(f"invalid json {cfg.name}: {exc}")

    if failures:
        print("\nFAILURES:")
        for item in failures:
            print(f"  - {item}")
        sys.exit(1)

    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
