#!/usr/bin/env python3
"""Star Coop promotion engine. No public distribution is performed by this module."""

import argparse
import json
import os
import sqlite3
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


def connect(db):
    path = Path(db).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(path))
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def initialize(db):
    with connect(db) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS coop_campaigns (
          id INTEGER PRIMARY KEY,
          name TEXT NOT NULL,
          objective TEXT NOT NULL,
          countries TEXT NOT NULL DEFAULT '[]',
          status TEXT NOT NULL DEFAULT 'draft'
            CHECK(status IN ('draft','approved')),
          approval_evidence TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS coop_promo_placements (
          id INTEGER PRIMARY KEY,
          campaign_id INTEGER NOT NULL REFERENCES coop_campaigns(id),
          site_name TEXT NOT NULL,
          site_url TEXT NOT NULL,
          format TEXT NOT NULL,
          consent_evidence TEXT NOT NULL,
          frequency_limit INTEGER NOT NULL CHECK(frequency_limit BETWEEN 1 AND 100),
          status TEXT NOT NULL DEFAULT 'candidate'
            CHECK(status IN ('candidate','approved')),
          approval_evidence TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS coop_promo_events (
          id INTEGER PRIMARY KEY,
          placement_id INTEGER NOT NULL REFERENCES coop_promo_placements(id),
          event_type TEXT NOT NULL CHECK(event_type IN ('impression','click','install')),
          event_key TEXT NOT NULL UNIQUE,
          reported_evidence TEXT NOT NULL,
          verification_evidence TEXT NOT NULL DEFAULT '',
          status TEXT NOT NULL DEFAULT 'reported'
            CHECK(status IN ('reported','verified')),
          created_at TEXT NOT NULL,
          verified_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_promo_placement_campaign
          ON coop_promo_placements(campaign_id);
        CREATE INDEX IF NOT EXISTS idx_promo_events_placement
          ON coop_promo_events(placement_id);
        """)


def campaign_create(db, name, objective, countries):
    if not name.strip() or not objective.strip():
        raise ValueError("Campaign name and objective are required")
    with connect(db) as c:
        cur = c.execute(
            """INSERT INTO coop_campaigns
            (name,objective,countries,created_at,updated_at)
            VALUES(?,?,?,?,?)""",
            (name.strip(), objective.strip(),
             json.dumps(countries), now(), now()))
        return cur.lastrowid


def campaign_approve(db, campaign_id, evidence):
    if len(evidence.strip()) < 8:
        raise ValueError("Approval evidence must contain at least 8 characters")
    with connect(db) as c:
        cur = c.execute(
            """UPDATE coop_campaigns SET status='approved',
            approval_evidence=?,updated_at=?
            WHERE id=? AND status='draft'""",
            (evidence.strip(), now(), campaign_id))
        if cur.rowcount != 1:
            raise ValueError("Campaign not found or not awaiting approval")


def placement_add(db, campaign_id, site_name, site_url, fmt,
                  consent_evidence, frequency_limit):
    parsed = urlparse(site_url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Placement URL must be a valid HTTPS URL")
    if not all(x.strip() for x in (site_name, fmt, consent_evidence)):
        raise ValueError("Site name, format, and consent evidence are required")
    if len(consent_evidence.strip()) < 8:
        raise ValueError("Consent evidence must contain at least 8 characters")
    if not 1 <= frequency_limit <= 100:
        raise ValueError("Frequency limit must be between 1 and 100")
    with connect(db) as c:
        campaign = c.execute(
            "SELECT status FROM coop_campaigns WHERE id=?", (campaign_id,)
        ).fetchone()
        if not campaign:
            raise ValueError("Campaign not found")
        if campaign["status"] != "approved":
            raise ValueError("Campaign must be owner-approved first")
        cur = c.execute(
            """INSERT INTO coop_promo_placements
            (campaign_id,site_name,site_url,format,consent_evidence,
             frequency_limit,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (campaign_id, site_name.strip(), site_url, fmt.strip(),
             consent_evidence.strip(), frequency_limit, now(), now()))
        return cur.lastrowid


def placement_approve(db, placement_id, evidence):
    if len(evidence.strip()) < 8:
        raise ValueError("Owner approval evidence must contain at least 8 characters")
    with connect(db) as c:
        cur = c.execute(
            """UPDATE coop_promo_placements SET status='approved',
            approval_evidence=?,updated_at=?
            WHERE id=? AND status='candidate'""",
            (evidence.strip(), now(), placement_id))
        if cur.rowcount != 1:
            raise ValueError("Placement not found or not awaiting approval")


def record_event(db, placement_id, event_type, event_key, evidence):
    if event_type not in ("impression", "click", "install"):
        raise ValueError("Unsupported event type")
    if not event_key.strip() or len(evidence.strip()) < 8:
        raise ValueError("Unique event key and evidence (8+ characters) required")
    with connect(db) as c:
        p = c.execute(
            "SELECT status FROM coop_promo_placements WHERE id=?",
            (placement_id,)).fetchone()
        if not p or p["status"] != "approved":
            raise ValueError("Placement must be approved before recording events")
        cur = c.execute(
            """INSERT INTO coop_promo_events
            (placement_id,event_type,event_key,reported_evidence,created_at)
            VALUES(?,?,?,?,?)""",
            (placement_id, event_type, event_key.strip(),
             evidence.strip(), now()))
        return cur.lastrowid


def verify_event(db, event_id, evidence):
    if len(evidence.strip()) < 8:
        raise ValueError("Verification evidence must contain at least 8 characters")
    with connect(db) as c:
        cur = c.execute(
            """UPDATE coop_promo_events SET status='verified',
            verification_evidence=?,verified_at=?
            WHERE id=? AND status='reported'""",
            (evidence.strip(), now(), event_id))
        if cur.rowcount != 1:
            raise ValueError("Event not found or already verified")


def report(db):
    with connect(db) as c:
        campaigns = c.execute(
            "SELECT status,COUNT(*) n FROM coop_campaigns GROUP BY status"
        ).fetchall()
        placements = c.execute(
            "SELECT status,COUNT(*) n FROM coop_promo_placements GROUP BY status"
        ).fetchall()
        events = c.execute("""
            SELECT event_type,status,COUNT(*) n
            FROM coop_promo_events GROUP BY event_type,status
        """).fetchall()
    return {
        "campaigns": {r["status"]: r["n"] for r in campaigns},
        "placements": {r["status"]: r["n"] for r in placements},
        "events": {
            f'{r["event_type"]}_{r["status"]}': r["n"] for r in events
        },
        "verified_totals": {
            kind: sum(r["n"] for r in events
                      if r["event_type"] == kind and r["status"] == "verified")
            for kind in ("impression", "click", "install")
        },
        "note": "Reported events are excluded from verified totals."
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", required=True,
                   help="Explicit database path; use the existing Coop DB when authorized")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("init")
    x = s.add_parser("campaign-add")
    x.add_argument("--name", required=True)
    x.add_argument("--objective", required=True)
    x.add_argument("--country", action="append", default=[])
    x = s.add_parser("campaign-approve")
    x.add_argument("--id", type=int, required=True)
    x.add_argument("--evidence", required=True)
    x = s.add_parser("placement-add")
    x.add_argument("--campaign-id", type=int, required=True)
    x.add_argument("--site", required=True)
    x.add_argument("--url", required=True)
    x.add_argument("--format", required=True)
    x.add_argument("--consent-evidence", required=True)
    x.add_argument("--frequency-limit", type=int, default=3)
    x = s.add_parser("placement-approve")
    x.add_argument("--id", type=int, required=True)
    x.add_argument("--evidence", required=True)
    x = s.add_parser("event")
    x.add_argument("--placement-id", type=int, required=True)
    x.add_argument("--type", choices=("impression","click","install"), required=True)
    x.add_argument("--key", required=True)
    x.add_argument("--evidence", required=True)
    x = s.add_parser("verify-event")
    x.add_argument("--id", type=int, required=True)
    x.add_argument("--evidence", required=True)
    s.add_parser("report")
    a = p.parse_args()
    try:
        if a.cmd == "init":
            initialize(a.db)
            print("Promotion tables initialized in the selected database.")
        elif a.cmd == "campaign-add":
            print("Campaign candidate:", campaign_create(
                a.db, a.name, a.objective, a.country))
        elif a.cmd == "campaign-approve":
            campaign_approve(a.db, a.id, a.evidence)
            print("Campaign owner approval recorded.")
        elif a.cmd == "placement-add":
            print("Placement candidate:", placement_add(
                a.db, a.campaign_id, a.site, a.url, a.format,
                a.consent_evidence, a.frequency_limit))
        elif a.cmd == "placement-approve":
            placement_approve(a.db, a.id, a.evidence)
            print("Placement owner approval recorded.")
        elif a.cmd == "event":
            print("Reported event:", record_event(
                a.db, a.placement_id, a.type, a.key, a.evidence))
        elif a.cmd == "verify-event":
            verify_event(a.db, a.id, a.evidence)
            print("Event verified.")
        elif a.cmd == "report":
            print(json.dumps(report(a.db), indent=2))
        return 0
    except (ValueError, sqlite3.IntegrityError) as e:
        p.exit(2, f"BLOCKED: {e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
