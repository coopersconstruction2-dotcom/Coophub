import sqlite3
import uuid
from datetime import datetime, timezone


def init_partner_tables(conn: sqlite3.Connection, schema_path: str = "partner_rules.sql") -> None:
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())


def register_partner(
    conn: sqlite3.Connection,
    partner_id: str,
    name: str,
    code: str,
    commission_bps: int = 1500,
    payout_rail: str = "cashapp",
    holdback_days: int = 14,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    offer_id = f"offer-{uuid.uuid4().hex[:8]}"
    with conn:
        conn.execute(
            """INSERT OR IGNORE INTO partners (partner_id, name, payout_rail, created_utc)
               VALUES (?, ?, ?, ?)""",
            (partner_id, name, payout_rail, now),
        )
        conn.execute(
            """INSERT OR IGNORE INTO partner_offers (offer_id, partner_id, code, commission_bps, holdback_days)
               VALUES (?, ?, ?, ?, ?)""",
            (offer_id, partner_id, code.upper(), commission_bps, holdback_days),
        )


def propose_partner_payout(
    conn: sqlite3.Connection,
    partner_id: str,
    period_label: str,
) -> dict:
    offer = conn.execute(
        "SELECT commission_bps FROM partner_offers WHERE partner_id = ? AND active = 1 LIMIT 1",
        (partner_id,),
    ).fetchone()
    bps = offer[0] if offer else 1000

    row = conn.execute(
        """SELECT
               COALESCE(SUM(CASE WHEN touch_type = 'conversion' THEN value_cents ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN touch_type = 'clawback' THEN value_cents ELSE 0 END), 0)
           FROM attribution_events
           WHERE partner_id = ?""",
        (partner_id,),
    ).fetchone()
    gross_cents, clawback_cents = int(row[0]), int(row[1])
    net_cents = max(0, gross_cents - clawback_cents)
    commission_cents = (net_cents * bps) // 10000

    proposal_id = f"prop-{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()
    with conn:
        conn.execute(
            """INSERT INTO partner_payout_proposals
               (proposal_id, partner_id, period_label, gross_cents, clawback_cents, commission_cents, status, created_utc)
               VALUES (?, ?, ?, ?, ?, ?, 'proposed', ?)""",
            (proposal_id, partner_id, period_label, gross_cents, clawback_cents, commission_cents, now),
        )
    return {
        "proposal_id": proposal_id,
        "partner_id": partner_id,
        "gross_cents": gross_cents,
        "clawback_cents": clawback_cents,
        "commission_cents": commission_cents,
        "status": "proposed",
    }
