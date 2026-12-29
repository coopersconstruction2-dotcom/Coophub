import csv
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path.home() / "coop" / "coop.sqlite3"
OUT_DIR = Path.home() / "coop" / "out" / "payouts"

ALLOWED_RAILS = ("cash_app", "paypal", "echeck", "bank_ach")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payout_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            recipient TEXT NOT NULL,
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            rail TEXT NOT NULL CHECK(rail IN ('cash_app','paypal','echeck','bank_ach')),
            status TEXT NOT NULL DEFAULT 'pending_review',
            external_ref TEXT,
            notes TEXT
        )
    """)
    conn.commit()
    return conn


def _normalize_rail(dest: str) -> str:
    d = (dest or "").strip().lower()
    if "paypal" in d:
        return "paypal"
    if "echeck" in d or "e-check" in d or "check" in d:
        return "echeck"
    if "ach" in d or "bank" in d:
        return "bank_ach"
    return "cash_app"


def add_payout(recipient, amount_usd, rail, notes=""):
    rail = rail.lower().strip()
    if rail not in ALLOWED_RAILS:
        raise ValueError(f"Unsupported rail '{rail}'. Use one of: {', '.join(ALLOWED_RAILS)}")
    cents = int(round(float(amount_usd) * 100))
    now = datetime.now(timezone.utc).isoformat()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO payout_ledger (created_at, recipient, amount_cents, rail, status, notes) VALUES (?,?,?,?,?,?)",
            (now, recipient, cents, rail, "pending_review", notes),
        )
        print(f"Queued payout #{cur.lastrowid}: ${cents/100:.2f} -> {recipient} [{rail}]")


def mark_cleared(payout_id, external_ref):
    external_ref = (external_ref or "").strip()
    if not external_ref or external_ref.lower().startswith(("test", "sim", "mock")):
        raise ValueError("A real non-test external_ref is required to mark a payout cleared.")
    with connect() as conn:
        cur = conn.execute(
            "UPDATE payout_ledger SET status='cleared', external_ref=? WHERE id=?",
            (external_ref, int(payout_id)),
        )
        if cur.rowcount == 0:
            raise LookupError(f"Payout #{payout_id} not found.")
        print(f"Cleared payout #{payout_id} with ref={external_ref}")


def sync_from_queue():
    tag_prefix = "queue_id="
    imported = 0
    skipped = 0
    with connect() as conn:
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_payout_ledger_source_queue_id
            ON payout_ledger(source_queue_id)
            WHERE source_queue_id IS NOT NULL
            """
        )
        queue_rows = conn.execute(
            """
            SELECT id, net_payout, destination, status, mode, idempotency_key
            FROM payout_queue
            WHERE status = 'ready' AND lower(mode) = 'live'
            ORDER BY id ASC
            """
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
                    """
                    INSERT INTO payout_ledger (created_at, recipient, amount_cents, rail, status, notes, source_queue_id)
                    VALUES (?,?,?,?,?,?,?)
                    """,
                    (now, "coop_primary", cents, rail, "pending_review", note, queue_id),
                )
                imported += 1
            except sqlite3.IntegrityError:
                skipped += 1
    print(f"Synced {imported} live ready row(s) from payout_queue into payout_ledger (skipped {skipped} duplicate(s)).")


def show_status():
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT rail, status, COUNT(*) AS cnt, COALESCE(SUM(amount_cents), 0) AS cents
            FROM payout_ledger
            GROUP BY rail, status
            ORDER BY rail, status
            """
        ).fetchall()
        q_ready = conn.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(net_payout), 0) AS total FROM payout_queue WHERE status='ready' AND lower(mode)='live'"
        ).fetchone()
    print(f"payout_queue live ready: {q_ready['cnt']} rows (${float(q_ready['total']):.2f})")
    for r in rows:
        print(f"  {r['rail']:9s} | {r['status']:14s} | {r['cnt']:3d} | ${r['cents']/100:8.2f}")


def export_batches():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    with connect() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM payout_ledger ORDER BY id ASC")]
    summary = {rail: {"count": 0, "total_usd": 0.0} for rail in ALLOWED_RAILS}
    for rail in ALLOWED_RAILS:
        rail_rows = [r for r in rows if r["rail"] == rail and r["status"] == "pending_review"]
        csv_path = OUT_DIR / f"{rail}_pending_{stamp}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "created_at", "recipient", "amount_usd", "rail", "status", "notes"])
            writer.writeheader()
            for r in rail_rows:
                writer.writerow({
                    "id": r["id"],
                    "created_at": r["created_at"],
                    "recipient": r["recipient"],
                    "amount_usd": f"{r['amount_cents']/100:.2f}",
                    "rail": r["rail"],
                    "status": r["status"],
                    "notes": r["notes"] or "",
                })
        summary[rail]["count"] = len(rail_rows)
        summary[rail]["total_usd"] = round(sum(r["amount_cents"] for r in rail_rows) / 100.0, 2)
    report_path = OUT_DIR / f"summary_{stamp}.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(report_path), "pending_by_rail": summary}, indent=2))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "export"
    if cmd == "add" and len(sys.argv) >= 5:
        add_payout(sys.argv[2], sys.argv[3], sys.argv[4], " ".join(sys.argv[5:]))
    elif cmd == "clear" and len(sys.argv) >= 4:
        mark_cleared(sys.argv[2], sys.argv[3])
    elif cmd == "sync":
        sync_from_queue()
    elif cmd == "status":
        show_status()
    else:
        export_batches()
