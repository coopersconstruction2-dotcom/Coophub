import sqlite3
from pathlib import Path
from app.marketplace_engine import calculate_quote, get_ledger_summary, upsert_offers

DB_PATH = str(Path(__file__).resolve().parent / "coop_travel.sqlite3")

SEED_OFFERS = [
    {"offer_id": "off_sample_htl", "vertical": "hotels", "provider_name": "demo_partner", "provider_ref": "HTL-101", "market_code": "US", "title": "Downtown Dallas Suite", "destination": "Dallas, TX", "list_price_cents": 24000, "member_price_cents": 20000, "commission_bps": 1200, "cashback_bps": 400, "points_rate": 2.0, "is_sponsored": 0},
    {"offer_id": "off_flt_dfw_nyc", "vertical": "flights", "provider_name": "partner_air", "provider_ref": "FLT-204", "market_code": "US", "title": "Roundtrip DFW to JFK", "destination": "New York, NY", "list_price_cents": 38000, "member_price_cents": 32500, "commission_bps": 700, "cashback_bps": 300, "points_rate": 3.0, "is_sponsored": 0},
    {"offer_id": "off_crs_galveston", "vertical": "cruises", "provider_name": "partner_cruise", "provider_ref": "CRS-509", "market_code": "US", "title": "5-Night Gulf & Caribbean Cruise", "destination": "Galveston, TX", "list_price_cents": 69000, "member_price_cents": 58000, "commission_bps": 1500, "cashback_bps": 500, "points_rate": 4.0, "is_sponsored": 1},
    {"offer_id": "off_rnt_austin", "vertical": "vacation_rentals", "provider_name": "partner_stays", "provider_ref": "RNT-812", "market_code": "US", "title": "Lakefront Casita (3 Nights)", "destination": "Austin, TX", "list_price_cents": 54000, "member_price_cents": 46500, "commission_bps": 1100, "cashback_bps": 400, "points_rate": 2.5, "is_sponsored": 0},
    {"offer_id": "off_exp_dallas", "vertical": "experiences", "provider_name": "partner_exp", "provider_ref": "EXP-310", "market_code": "US", "title": "Arts District & Culinary Tour", "destination": "Dallas, TX", "list_price_cents": 11000, "member_price_cents": 8800, "commission_bps": 1400, "cashback_bps": 500, "points_rate": 2.0, "is_sponsored": 0},
]


def ensure_offer_columns(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(travel_offers)").fetchall()}
    with conn:
        if "last_synced_at" not in cols:
            conn.execute("ALTER TABLE travel_offers ADD COLUMN last_synced_at TEXT NOT NULL DEFAULT '1970-01-01T00:00:00+00:00'")
        if "expires_at" not in cols:
            conn.execute("ALTER TABLE travel_offers ADD COLUMN expires_at TEXT")


def run_check() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        ensure_offer_columns(conn)
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        triggers = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall()]
    finally:
        conn.close()

    count = upsert_offers(DB_PATH, SEED_OFFERS)
    q = calculate_quote(24000, 20000, 1500, 1200, 400, 2.0)
    assert q.final_customer_pay_cents == 18500
    assert q.superbuddy71_share_cents == 740
    summary = get_ledger_summary(DB_PATH)

    print("INTEGRITY:", integrity)
    print("TABLES:", tables)
    print("TRIGGERS:", triggers)
    print("SYNCED_OFFERS:", count)
    print("LEDGER_SUMMARY:", summary)


if __name__ == "__main__":
    run_check()
