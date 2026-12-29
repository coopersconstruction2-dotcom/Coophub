import csv
import json
import sqlite3
import uuid
from datetime import datetime, timezone


def record_attribution(
    conn: sqlite3.Connection,
    channel: str,
    touch_type: str,
    value_cents: int,
    partner_id: str | None = None,
    code: str | None = None,
    currency: str = "USD",
    meta: dict | None = None,
    event_id: str | None = None,
    ts_utc: str | None = None,
) -> str:
    eid = event_id or str(uuid.uuid4())
    ts = ts_utc or datetime.now(timezone.utc).isoformat()
    meta_json = json.dumps(meta or {}, sort_keys=True, separators=(",", ":"))
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO attribution_events
               (id, ts_utc, channel, partner_id, code, touch_type, value_cents, currency, meta_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (eid, ts, channel, partner_id, code, touch_type, int(value_cents), currency, meta_json),
        )
    return eid


def import_csv(conn: sqlite3.Connection, csv_path: str) -> int:
    count = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            record_attribution(
                conn=conn,
                event_id=row.get("id") or None,
                ts_utc=row.get("ts_utc") or None,
                channel=row["channel"],
                partner_id=row.get("partner_id") or None,
                code=row.get("code") or None,
                touch_type=row["touch_type"],
                value_cents=int(row.get("value_cents") or 0),
                currency=row.get("currency") or "USD",
                meta={"source": "csv"},
            )
            count += 1
    return count


def rollup(conn: sqlite3.Connection):
    return conn.execute(
        """SELECT
               channel,
               COALESCE(partner_id, 'unassigned') AS partner_id,
               SUM(CASE WHEN touch_type = 'conversion' THEN value_cents ELSE 0 END) AS gross_cents,
               SUM(CASE WHEN touch_type = 'clawback' THEN value_cents ELSE 0 END) AS clawback_cents,
               SUM(CASE WHEN touch_type = 'conversion' THEN value_cents ELSE 0 END)
                 - SUM(CASE WHEN touch_type = 'clawback' THEN value_cents ELSE 0 END) AS net_cents
           FROM attribution_events
           GROUP BY channel, partner_id
           ORDER BY net_cents DESC"""
    ).fetchall()
