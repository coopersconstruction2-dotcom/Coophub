#!/usr/bin/env python3
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

COOP_DIR = Path.home() / "coop"
if str(COOP_DIR) not in sys.path:
    sys.path.insert(0, str(COOP_DIR))

from lead_to_offer import log_lead_and_offer
from cashout_queue import init_payout_queue

LEDGER_DB = Path.home() / "coop_work_ledger.db"
MASTER_DB = COOP_DIR / "coop.sqlite3"

DEFAULT_RAIL = os.environ.get("COOP_PAY_RAIL", "cash_app")  # "cash_app", "paypal", or "echeck"
CASHTAG = os.environ.get("COOP_CASHTAG", "$YourCashtag")
PAYPAL_HANDLE = os.environ.get("COOP_PAYPAL", "you@example.com")
ECHECK_NOTE = os.environ.get("COOP_ECHECK", "Payable via e-Check upon invoice approval")

def run_full_pickup_to_payout() -> int:
    if not LEDGER_DB.exists() or not MASTER_DB.exists():
        return 0

    init_payout_queue(MASTER_DB)
    lconn = sqlite3.connect(str(LEDGER_DB))
    lconn.row_factory = sqlite3.Row
    mconn = sqlite3.connect(str(MASTER_DB))
    mconn.row_factory = sqlite3.Row

    # Reset already-synced rows once if they never went through log_lead_and_offer
    rows = lconn.execute(
        """
        SELECT * FROM opportunities
        WHERE approved_by_user = 1
          AND status NOT IN ('rejected_location', 'offer_and_payout_ready')
        """
    ).fetchall()

    processed = 0
    now_iso = datetime.now(timezone.utc).isoformat()
    now_epoch = int(time.time())

    for r in rows:
        opp_id = r["id"]
        ref_code = f"LEAD-OPP-{opp_id}"
        title = (r["title"] or f"Opportunity #{opp_id}").strip()
        source = (r["source"] or "coop_scout").strip()
        summary = (r["assignment_summary"] or title).strip()
        quote_str = f"{float(r['verified_payout'] or 150.0):.2f}"

        subprocess.run(
            [sys.executable, str(COOP_DIR / "prep_opp_draft.py"), str(opp_id)],
            check=False,
        )

        deliverables = [
            f"Custom automation & workflow solution for {title}",
            "Production-tested Python/SQLite implementation & QA checklist",
            "Deployment & handover documentation",
        ]

        offer_res = log_lead_and_offer(
            ref_code=ref_code,
            source_channel=source,
            client_name=title[:80],
            summary=summary[:300],
            deliverables=deliverables,
            price_dollars=quote_str,
            rail=DEFAULT_RAIL,
            cashtag=CASHTAG,
            paypal_handle_or_email=PAYPAL_HANDLE,
            echeck_note=ECHECK_NOTE,
            db_path=MASTER_DB,
        )

        idem_key = f"deliverable-opp-{opp_id}-{hashlib.sha1(ref_code.encode()).hexdigest()[:8]}"
        payload = json.dumps({
            "title": f"Deliverable Pack: {title}",
            "client": f"{title} ({ref_code})",
            "notes": f"Offer brief: {offer_res['brief_path']} | Rail: {DEFAULT_RAIL}",
            "items": deliverables,
        })

        with mconn:
            mconn.execute(
                """
                INSERT OR IGNORE INTO tasks (
                    idempotency_key, task_type, target_key, payload_json,
                    status, priority, attempt_count, max_attempts, run_after, created_at, updated_at
                )
                VALUES (?, 'deliverable_pack', ?, ?, 'queued', 85, 0, 3, ?, ?, ?)
                """,
                (idem_key, ref_code.lower(), payload, now_epoch, now_epoch, now_epoch),
            )
            task_row = mconn.execute(
                "SELECT id FROM tasks WHERE idempotency_key = ?", (idem_key,)
            ).fetchone()
            task_id = task_row["id"] if task_row else opp_id

            gross = float(quote_str)
            mconn.execute(
                """
                INSERT OR IGNORE INTO payout_queue (
                    source_db, source_task_id, idempotency_key, mode,
                    gross_payout, actual_cost, coop_share_15, net_payout,
                    destination, status, cashout_ref, created_at
                )
                VALUES (?, ?, ?, 'live', ?, 0.0, 0.0, ?, ?, 'ready', ?, ?)
                """,
                (
                    str(MASTER_DB),
                    task_id,
                    f"payout-{ref_code.lower()}",
                    gross,
                    gross,
                    DEFAULT_RAIL,
                    ref_code,
                    now_iso,
                ),
            )

        with lconn:
            lconn.execute(
                "UPDATE opportunities SET status = 'offer_and_payout_ready', updated_at = datetime('now') WHERE id = ?",
                (opp_id,),
            )
        processed += 1

    return processed

if __name__ == "__main__":
    count = run_full_pickup_to_payout()
    print(f"End-to-end pickup -> offer -> payout armed for {count} opportunities.")
