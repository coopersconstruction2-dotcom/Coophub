import json
import sqlite3
import sys
import uuid
from datetime import datetime, timezone


def record_clawback(
    partner_id: str,
    amount_cents: int,
    code: str = "",
    note: str = "refund_or_chargeback",
    db_path: str = "coop.sqlite3",
) -> dict:
    if amount_cents <= 0:
        raise SystemExit("amount_cents must be > 0")
    conn = sqlite3.connect(db_path)
    row_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    meta = json.dumps({"note": note})
    with conn:
        conn.execute(
            """INSERT INTO attribution_events
               (id, ts_utc, channel, partner_id, code, touch_type, value_cents, currency, meta_json)
               VALUES (?, ?, 'partner_ledger', ?, ?, 'clawback', ?, 'USD', ?)""",
            (row_id, now, partner_id, code.upper(), int(amount_cents), meta),
        )
    row = conn.execute(
        """SELECT
               COALESCE(SUM(CASE WHEN touch_type = 'conversion' THEN value_cents ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN touch_type = 'clawback' THEN value_cents ELSE 0 END), 0)
           FROM attribution_events WHERE partner_id = ?""",
        (partner_id,),
    ).fetchone()
    gross, claw = int(row[0]), int(row[1])
    net = max(0, gross - claw)
    return {
        "id": row_id,
        "partner_id": partner_id,
        "gross_cents": gross,
        "clawback_cents": claw,
        "net_cents": net,
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("Usage: python3 coop_clawback.py <partner_id> <amount_cents> [CODE]")
    pid = sys.argv[1]
    amt = int(sys.argv[2])
    code = sys.argv[3] if len(sys.argv) > 3 else ""
    print(record_clawback(pid, amt, code))
