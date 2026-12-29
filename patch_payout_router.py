#!/usr/bin/env python3
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

target = Path.home() / "coop" / "payout_router.py"
src = target.read_text(encoding="utf-8")

old_connect = """                        CREATE TABLE IF NOT EXISTS payout_ledger (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    created_at TEXT NOT NULL,
                                    recipient TEXT NOT NULL,
                                    amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
                                    rail TEXT NOT NULL CHECK(rail IN ('cash_app','paypal','echeck','bank_ach')),
                                    status TEXT NOT NULL DEFAULT 'pending_review',
                                    external_ref TEXT,
                                    notes TEXT
                                )"""

new_connect = """                        CREATE TABLE IF NOT EXISTS payout_ledger (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    created_at TEXT NOT NULL,
                                    recipient TEXT NOT NULL,
                                    amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
                                    rail TEXT NOT NULL CHECK(rail IN ('cash_app','paypal','echeck','bank_ach')),
                                    status TEXT NOT NULL DEFAULT 'pending_review',
                                    external_ref TEXT,
                                    notes TEXT,
                                    source_queue_id INTEGER
                                )"""

old_sync = """def sync_from_queue():
    tag_prefix = "queue_id="
    imported = 0
    with connect() as conn:
        existing_notes = [
            r["notes"] for r in conn.execute("SELECT notes FROM payout_ledger WHERE notes LIKE 'queue_id=%'")
        ]
        queue_rows = conn.execute(
            \"\"\"
            SELECT id, net_payout, destination, status, mode, idempotency_key
            FROM payout_queue
            WHERE status = 'ready' AND lower(mode) = 'live'
            ORDER BY id ASC
            \"\"\"
        ).fetchall()
        now = datetime.now(timezone.utc).isoformat()
        for q in queue_rows:
            note = f"{tag_prefix}{q['id']} key={q['idempotency_key']}"
            if any(n and n.startswith(f"{tag_prefix}{q['id']} ") for n in existing_notes):
                continue
            cents = int(round(float(q["net_payout"]) * 100))
            if cents <= 0:
                continue
            rail = _normalize_rail(q["destination"])
            conn.execute(
                \"\"\"
                INSERT INTO payout_ledger (created_at, recipient, amount_cents, rail, status, notes)
                VALUES (?,?,?,?,?,?)
                \"\"\",
                (now, "coop_primary", cents, rail, "pending_review", note),
            )
            imported += 1
    print(f"Synced {imported} live ready row(s) from payout_queue into payout_ledger.")"""

new_sync = """def sync_from_queue():
    tag_prefix = "queue_id="
    imported = 0
    skipped = 0
    with connect() as conn:
        conn.execute(
            \"\"\"
            CREATE UNIQUE INDEX IF NOT EXISTS idx_payout_ledger_source_queue_id
            ON payout_ledger(source_queue_id)
            WHERE source_queue_id IS NOT NULL
            \"\"\"
        )
        queue_rows = conn.execute(
            \"\"\"
            SELECT id, net_payout, destination, status, mode, idempotency_key
            FROM payout_queue
            WHERE status = 'ready' AND lower(mode) = 'live'
            ORDER BY id ASC
            \"\"\"
        ).fetchall()
        now = datetime.now(timezone.utc).isoformat()
        for q in queue_rows:
            queue_id = int(q["id"])
            note = f"{tag_prefix}{queue_id} key={q['idempotency_key']}"
            cents = int(round(float(q["net_payout"]) * 100))
            if cents <= 0:
                continue
            rail = _normalize_rail(q["destination"])
            try:
                conn.execute(
                    \"\"\"
                    INSERT INTO payout_ledger (created_at, recipient, amount_cents, rail, status, notes, source_queue_id)
                    VALUES (?,?,?,?,?,?,?)
                    \"\"\",
                    (now, "coop_primary", cents, rail, "pending_review", note, queue_id),
                )
                imported += 1
            except sqlite3.IntegrityError:
                skipped += 1
    print(f"Synced {imported} live ready row(s) from payout_queue into payout_ledger (skipped {skipped} duplicate(s)).")"""

if old_sync not in src:
    print("ERROR: Could not find expected sync_from_queue block in payout_router.py", file=sys.stderr)
    sys.exit(1)

stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
backup_path = Path.home() / "coop" / "repair_backups" / f"payout_router.py.{stamp}.bak"
shutil.copy2(target, backup_path)
target.write_text(src.replace(old_connect, new_connect, 1).replace(old_sync, new_sync, 1), encoding="utf-8")
print(f"Backed up to {backup_path}")
print(f"Patched {target} successfully.")
