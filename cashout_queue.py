# --- PAYOUT_GUARD_HOOK ---
import json as _guard_json
import sys as _guard_sys
from pathlib import Path as _GuardPath

_DIRECT_PUBLISH = _GuardPath(__file__).resolve().parent / "coop_direct_publish"
if str(_DIRECT_PUBLISH) not in _guard_sys.path:
    _guard_sys.path.insert(0, str(_DIRECT_PUBLISH))

from payout_guard import UnverifiedPayoutError, assert_can_settle  # noqa: E402

def guard_payout_settlement(rail_name: str, tx_ref: str | None, rail_choice_path: _GuardPath | None = None) -> str:
    cfg = {"enabled": True, "payout_method": "bank", "tx_ref": tx_ref}
    path = rail_choice_path or (_DIRECT_PUBLISH / "rail_choice.json")
    if path.exists():
        rails = _guard_json.loads(path.read_text()).get("rails", {})
        if rail_name in rails:
            cfg = {**rails[rail_name], "tx_ref": tx_ref}
    return assert_can_settle(rail_name, cfg)
# --- END PAYOUT_GUARD_HOOK ---

#!/usr/bin/env python3
"""Coop payout staging and owner-reviewed payment verification."""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional

BANK_PORTAL_URL = os.environ.get("COOP_BANK_PORTAL_URL", "").strip()
DEFAULT_DB = Path(__file__).resolve().parent / "coop.sqlite3"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _money(value) -> Decimal:
    try:
        result = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Invalid monetary amount.")
    if not result.is_finite():
        raise ValueError("Monetary amount must be finite.")
    return result


def _columns(conn, table: str) -> set:
    return {
        row[1]
        for row in conn.execute(f'PRAGMA table_info("{table}")')
    }


def init_payout_queue(db_path: Path = DEFAULT_DB) -> None:
    """Create the existing queue if absent and add only missing columns."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    additions = {
        "evidence_path": "TEXT",
        "evidence_sha256": "TEXT",
        "evidence_submitted_at": "TEXT",
        "payment_transaction_ref": "TEXT",
        "payment_amount": "REAL",
        "payment_date": "TEXT",
        "verification_status": "TEXT NOT NULL DEFAULT 'not_submitted'",
        "verified_at": "TEXT",
        "verification_notes": "TEXT",
    }

    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS payout_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_db TEXT NOT NULL,
                source_task_id INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                mode TEXT NOT NULL DEFAULT 'live',
                gross_payout REAL NOT NULL,
                actual_cost REAL NOT NULL DEFAULT 0.0,
                coop_share_15 REAL NOT NULL DEFAULT 0.0,
                net_payout REAL NOT NULL,
                destination TEXT NOT NULL DEFAULT 'bank_transfer',
                status TEXT NOT NULL DEFAULT 'ready',
                cashout_ref TEXT,
                created_at TEXT NOT NULL,
                notified_at TEXT,
                cashed_out_at TEXT
            )
        """)

        existing = _columns(conn, "payout_queue")
        for name, definition in additions.items():
            if name not in existing:
                conn.execute(
                    f'ALTER TABLE payout_queue ADD COLUMN "{name}" {definition}'
                )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_payout_queue_status
            ON payout_queue (status)
        """)


def _send_termux_alert(
    title: str,
    content: str,
    open_cashapp: bool = False,
    open_bank_url: bool = False,
) -> bool:
    """Send a local notification; opening a bank/payout URL is optional."""
    notified = False
    if shutil.which("termux-notification"):
        try:
            subprocess.run(
                ["termux-notification", "--title", title, "--content", content],
                check=False,
                timeout=10,
            )
            notified = True
        except Exception:
            notified = False

    if (open_bank_url or open_cashapp) and BANK_PORTAL_URL and shutil.which("termux-open-url"):
        try:
            subprocess.run(
                ["termux-open-url", BANK_PORTAL_URL],
                check=False,
                timeout=10,
            )
        except Exception:
            pass
    return notified


def stage_and_notify_task(
    task_row: dict,
    db_path: Path = DEFAULT_DB,
    source_db_label: str = "coop.sqlite3",
    mode: str = "live",
    open_cashapp: bool = False,
    open_bank_url: bool = False,
) -> dict:
    """Stage an eligible completed task once; staging is not proof of payment."""
    init_payout_queue(db_path)

    status = (task_row.get("status") or "").strip().lower()
    task_type = (task_row.get("task_type") or "").strip().lower()
    task_id = task_row.get("id")
    actual_payout = float(task_row.get("actual_payout") or 0.0)
    actual_cost = float(task_row.get("actual_cost") or 0.0)

    if mode != "live":
        return {"staged": False, "reason": f"skipped_mode:{mode}"}
    if task_type == "noop":
        return {"staged": False, "reason": "skipped_task_type:noop"}
    if status != "completed":
        return {"staged": False, "reason": f"skipped_status:{status}"}
    if actual_payout <= 0:
        return {"staged": False, "reason": "skipped_non_positive_payout"}
    if task_id is None:
        return {"staged": False, "reason": "missing_task_id"}

    coop_share_15 = round(
        float(
            task_row["coop_share_15"]
            if task_row.get("coop_share_15") is not None
            else actual_payout * 0.15
        ),
        2,
    )
    net_payout = round(actual_payout - actual_cost - coop_share_15, 2)
    idem_key = f"{source_db_label}:task:{task_id}"
    now = _utc_now()

    with sqlite3.connect(str(db_path)) as conn:
        cur = conn.execute("""
            INSERT OR IGNORE INTO payout_queue (
                source_db, source_task_id, idempotency_key, mode,
                gross_payout, actual_cost, coop_share_15, net_payout,
                destination, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'bank_transfer', 'ready', ?)
        """, (
            source_db_label, int(task_id), idem_key, mode,
            actual_payout, actual_cost, coop_share_15, net_payout, now,
        ))

        if cur.rowcount <= 0:
            return {
                "staged": False,
                "reason": "duplicate_idempotency_key",
                "key": idem_key,
            }

        dry_run = os.environ.get("COOP_CASHOUT_DRY_RUN", "0") == "1"
        msg = (
            f"Task #{task_id} ready -> Cash App: ${net_payout:.2f} net "
            f"(${actual_payout:.2f} gross, -${actual_cost:.2f} cost, "
            f"-${coop_share_15:.2f} share)"
        )
        print(f"[PAYOUT_READY] {msg}")

        notified_at = None
        if not dry_run and _send_termux_alert(
            "Coop Bank Payout Ready", msg, open_bank_url=(open_bank_url or open_cashapp)
        ):
            notified_at = _utc_now()
            conn.execute(
                "UPDATE payout_queue SET notified_at = ? WHERE idempotency_key = ?",
                (notified_at, idem_key),
            )

    return {
        "staged": True,
        "idempotency_key": idem_key,
        "net_payout": net_payout,
        "notified_at": notified_at,
        "verification_status": "not_submitted",
    }


def submit_payment_evidence(
    queue_id: int,
    evidence_path,
    transaction_ref: str,
    payment_amount,
    payment_date: str,
    db_path: Path = DEFAULT_DB,
) -> dict:
    """Record evidence metadata after checking file, reference, date and amount.

    Submission records evidence but does not authenticate the payer or receipt.
    """
    init_payout_queue(db_path)

    ref = str(transaction_ref or "").strip()
    if not ref:
        raise ValueError("A transaction reference is required.")

    try:
        parsed_date = date.fromisoformat(str(payment_date))
    except (TypeError, ValueError):
        raise ValueError("Payment date must use YYYY-MM-DD.")

    path = Path(evidence_path).expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("Evidence path must identify a regular file.")
    if path.stat().st_size <= 0:
        raise ValueError("Evidence file is empty.")

    amount = _money(payment_amount)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    evidence_hash = digest.hexdigest()

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM payout_queue WHERE id = ?", (int(queue_id),)
        ).fetchone()
        if row is None:
            raise ValueError("Payout queue record not found.")

        expected = _money(row["net_payout"])
        if amount != expected:
            raise ValueError(
                f"Payment amount mismatch: expected {expected}, received {amount}."
            )

        if row["verification_status"] == "owner_verified":
            raise ValueError("This payout is already owner-verified.")

        conn.execute("""
            UPDATE payout_queue
            SET evidence_path = ?,
                evidence_sha256 = ?,
                evidence_submitted_at = ?,
                payment_transaction_ref = ?,
                payment_amount = ?,
                payment_date = ?,
                verification_status = 'evidence_submitted',
                verified_at = NULL,
                verification_notes = ?
            WHERE id = ?
        """, (
            str(path), evidence_hash, _utc_now(), ref,
            float(amount), parsed_date.isoformat(),
            "Evidence submitted; authenticity not independently established.",
            int(queue_id),
        ))

    return {
        "submitted": True,
        "queue_id": int(queue_id),
        "verification_status": "evidence_submitted",
        "evidence_sha256": evidence_hash,
        "amount": float(amount),
        "payment_date": parsed_date.isoformat(),
        "owner_review_required": True,
    }


def owner_verify_payment(
    queue_id: int,
    confirm: bool = False,
    notes: str = "",
    db_path: Path = DEFAULT_DB,
) -> dict:
    """Owner-confirm a previously submitted, unchanged evidence file.

    The caller must explicitly pass confirm=True after reviewing the evidence.
    """
    if confirm is not True:
        raise PermissionError("Explicit owner confirmation is required.")

    init_payout_queue(db_path)

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM payout_queue WHERE id = ?", (int(queue_id),)
        ).fetchone()

        if row is None:
            raise ValueError("Payout queue record not found.")
        if row["verification_status"] != "evidence_submitted":
            raise ValueError("Evidence must be submitted before owner verification.")

        path_text = row["evidence_path"]
        expected_hash = row["evidence_sha256"]
        if not path_text or not expected_hash:
            raise ValueError("Evidence path or hash is missing.")

        path = Path(path_text)
        if not path.is_file():
            raise ValueError("Evidence file is no longer available.")

        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected_hash:
            raise ValueError("Evidence file hash changed; verification refused.")

        if not row["payment_transaction_ref"]:
            raise ValueError("Transaction reference is missing.")
        if row["payment_amount"] is None or row["payment_date"] is None:
            raise ValueError("Payment amount or date is missing.")
        if _money(row["payment_amount"]) != _money(row["net_payout"]):
            raise ValueError("Recorded payment amount no longer matches net payout.")

        verified_at = _utc_now()
        conn.execute("""
            UPDATE payout_queue
            SET verification_status = 'owner_verified',
                verified_at = ?,
                verification_notes = ?
            WHERE id = ?
              AND verification_status = 'evidence_submitted'
        """, (
            verified_at,
            str(notes or "Owner reviewed submitted evidence and confirmed payment."),
            int(queue_id),
        ))

    return {
        "verified": True,
        "queue_id": int(queue_id),
        "verification_status": "owner_verified",
        "verified_at": verified_at,
        "confirmation_type": "owner_review",
    }


def mark_cashed_out(
    queue_id: int,
    cashout_ref: Optional[str] = None,
    db_path: Path = DEFAULT_DB,
) -> None:
    """Record cashout status only; this does not verify payment."""
    init_payout_queue(db_path)
    with sqlite3.connect(str(db_path)) as conn:
        # PAYOUT_GUARD_MARK_CASHED_OUT
        guard_payout_settlement("direct_merchant", cashout_ref)
        conn.execute("""
            UPDATE payout_queue
            SET status = 'cashed_out',
                cashout_ref = COALESCE(?, cashout_ref),
                cashed_out_at = ?
            WHERE id = ?
        """, (cashout_ref, _utc_now(), int(queue_id)))


def summary(db_path: Path = DEFAULT_DB) -> dict:
    """Summarize queue status and separately report owner-verified amounts."""
    init_payout_queue(db_path)

    with sqlite3.connect(str(db_path)) as conn:
        rows = conn.execute("""
            SELECT status, COUNT(*), COALESCE(SUM(net_payout), 0.0)
            FROM payout_queue
            GROUP BY status
        """).fetchall()

        verification_rows = conn.execute("""
            SELECT verification_status, COUNT(*),
                   COALESCE(SUM(net_payout), 0.0)
            FROM payout_queue
            GROUP BY verification_status
        """).fetchall()

        verified = conn.execute("""
            SELECT COUNT(*), COALESCE(SUM(net_payout), 0.0)
            FROM payout_queue
            WHERE verification_status = 'owner_verified'
        """).fetchone()

        total = conn.execute("""
            SELECT COUNT(*), COALESCE(SUM(net_payout), 0.0)
            FROM payout_queue
        """).fetchone()

    result = {
        row[0]: {
            "count": row[1],
            "net_payout": round(float(row[2]), 2),
        }
        for row in rows
    }
    result["_verification"] = {
        row[0]: {
            "count": row[1],
            "net_payout": round(float(row[2]), 2),
        }
        for row in verification_rows
    }
    result["_totals"] = {
        "record_count": total[0],
        "recorded_net_payout": round(float(total[1]), 2),
        "owner_verified_count": verified[0],
        "owner_verified_net_payout": round(float(verified[1]), 2),
        "not_owner_verified_count": total[0] - verified[0],
        "not_owner_verified_net_payout": round(
            float(total[1]) - float(verified[1]), 2
        ),
    }
    return result


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
