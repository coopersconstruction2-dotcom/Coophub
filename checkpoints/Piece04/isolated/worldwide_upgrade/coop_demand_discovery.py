"""Coop Worldwide Demand Discovery — safe candidate intake."""

import json
from urllib.parse import urlparse


REQUIRED_FIELDS = ("name", "source_url")

OPTIONAL_FIELDS = (
    "website",
    "contact_route",
    "fit_evidence",
    "unknowns",
    "country",
    "city",
    "business_match",
)


def validate_candidate(record):
    if not isinstance(record, dict):
        raise ValueError("Candidate must be a JSON object")

    for field in REQUIRED_FIELDS:
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f"Missing required field: {field}")

    source = urlparse(record["source_url"].strip())
    if source.scheme != "https" or not source.netloc:
        raise ValueError("Source URL must be a valid HTTPS URL")

    website = record.get("website")
    if website:
        parsed = urlparse(website.strip())
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Website must be a valid HTTPS URL")

    result = {
        "name": record["name"].strip(),
        "source_url": record["source_url"].strip(),
        "status": "candidate",
        "already_contacted": 0,
        "paid_buyer_confirmed": 0,
    }

    for field in OPTIONAL_FIELDS:
        value = record.get(field)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"{field} must be text")
            result[field] = value.strip()

    result.setdefault("unknowns", "Not yet independently verified")
    result.setdefault("fit_evidence", "")
    result.setdefault("contact_route", "")

    return result


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Validate a Coop public-demand candidate"
    )
    parser.add_argument("--input", required=True)
    args = parser.parse_args()

    with open(args.input, encoding="utf-8") as file:
        record = json.load(file)

    candidate = validate_candidate(record)
    print(json.dumps(candidate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()


# Public-source directory. These are discovery channels, not verified leads.
SOURCE_REGISTRY = [
    {
        "category": "gaming",
        "channels": [
            "public gaming communities",
            "public game forums",
            "public partnership requests",
            "public game marketplace discussions",
        ],
        "queries": [
            "gaming community looking for partnerships",
            "public gaming group seeking sponsors",
            "game developers seeking promotion",
        ],
    },
    {
        "category": "entertainment",
        "channels": [
            "public entertainment forums",
            "public streaming discussions",
            "public creator communities",
        ],
        "queries": [
            "people seeking free entertainment services",
            "public streaming service recommendations",
            "creators seeking entertainment partnerships",
        ],
    },
    {
        "category": "internet_connectivity",
        "channels": [
            "public connectivity discussions",
            "public broadband requests",
            "public community technology forums",
        ],
        "queries": [
            "businesses seeking internet connectivity",
            "communities seeking Wi-Fi solutions",
            "public broadband service requests",
        ],
    },
    {
        "category": "discounts",
        "channels": [
            "public deal communities",
            "public merchant discussions",
            "public promotion requests",
        ],
        "queries": [
            "businesses seeking promotional partnerships",
            "merchants seeking new customers",
            "public requests for local discounts",
        ],
    },
    {
        "category": "studio",
        "channels": [
            "public creator communities",
            "public production forums",
            "public freelance project requests",
        ],
        "queries": [
            "people seeking recording studio services",
            "creators seeking production services",
            "public audio and video production requests",
        ],
    },
    {
        "category": "software_business_services",
        "channels": [
            "public software forums",
            "public business-service requests",
            "public small-business communities",
        ],
        "queries": [
            "businesses seeking software solutions",
            "small businesses requesting technology services",
            "public requests for business automation",
        ],
    },
]


def list_demand_sources(category=None):
    """Return public discovery channels and queries without claiming demand."""
    if category is None:
        return [dict(item) for item in SOURCE_REGISTRY]

    key = category.strip().lower()
    matches = [dict(item) for item in SOURCE_REGISTRY
               if item["category"] == key]

    if not matches:
        raise ValueError("Unknown demand category: " + key)

    return matches

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import re
import sqlite3
from typing import Literal
from urllib.parse import urlunparse

VerificationStatus = Literal[
    "unverified",
    "verified_public",
    "needs_review",
    "rejected",
]

COOP_BUSINESS_LANES = (
    "studio",
    "kitchen",
    "office",
    "service",
    "construction",
    "platform",
)


def normalize_url(raw_url: str) -> str:
    """Normalize URLs for deterministic duplicate detection."""
    parsed = urlparse(raw_url.strip())
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = re.sub(r"/+$", "", parsed.path or "")
    return urlunparse((scheme, netloc, path, "", "", ""))


def _clean_loc(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


@dataclass(frozen=True)
class DiscoveryRecord:
    title: str
    source_url: str
    source_category: str
    country: str
    city: str
    business_lane: str
    evidence: str
    access_method: str = "public_feed_or_api"
    verification_status: VerificationStatus = "unverified"
    date_discovered: str = field(
        default_factory=lambda: date.today().isoformat()
    )
    record_id: str = ""

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("DiscoveryRecord requires a non-empty title.")
        norm_url = normalize_url(self.source_url)
        if not norm_url or not urlparse(norm_url).netloc:
            raise ValueError(f"Invalid source_url: {self.source_url!r}")
        if not self.country.strip() or not self.city.strip():
            raise ValueError("DiscoveryRecord requires both country and city.")
        lane = self.business_lane.strip().lower()
        if lane not in COOP_BUSINESS_LANES:
            raise ValueError(
                f"Unsupported business_lane {self.business_lane!r}. "
                f"Expected one of {COOP_BUSINESS_LANES}."
            )
        if not self.evidence.strip():
            raise ValueError("DiscoveryRecord requires public evidence notes.")

        fingerprint = "|".join([
            norm_url,
            _clean_loc(self.country),
            _clean_loc(self.city),
            lane,
        ])
        digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]

        object.__setattr__(self, "business_lane", lane)
        object.__setattr__(self, "record_id", self.record_id or f"disc_{digest}")


DISCOVERY_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS worldwide_discoveries (
    record_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    normalized_url TEXT NOT NULL,
    source_category TEXT NOT NULL,
    access_method TEXT NOT NULL,
    country TEXT NOT NULL,
    city TEXT NOT NULL,
    business_lane TEXT NOT NULL,
    evidence TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    date_discovered TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_discoveries_lane_loc
    ON worldwide_discoveries (business_lane, country, city);

CREATE INDEX IF NOT EXISTS idx_discoveries_status
    ON worldwide_discoveries (verification_status);
"""


class DiscoveryCollector:
    """Duplicate-safe collector backed by the existing Coop SQLite connection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.executescript(DISCOVERY_SCHEMA_SQL)
        self.conn.commit()

    def intake(self, record: DiscoveryRecord) -> tuple[str, bool]:
        now = datetime.now(timezone.utc).isoformat()
        norm_url = normalize_url(record.source_url)

        with self.conn:
            existing = self.conn.execute(
                "SELECT record_id FROM worldwide_discoveries WHERE record_id = ?",
                (record.record_id,),
            ).fetchone()
            if existing:
                return record.record_id, False

            self.conn.execute(
                """
                INSERT INTO worldwide_discoveries (
                    record_id, title, source_url, normalized_url,
                    source_category, access_method, country, city,
                    business_lane, evidence, verification_status,
                    date_discovered, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.record_id,
                    record.title.strip(),
                    record.source_url.strip(),
                    norm_url,
                    record.source_category.strip(),
                    record.access_method.strip(),
                    record.country.strip(),
                    record.city.strip(),
                    record.business_lane,
                    record.evidence.strip(),
                    record.verification_status,
                    record.date_discovered,
                    now,
                    now,
                ),
            )
        return record.record_id, True

    def intake_batch(self, records: list[DiscoveryRecord]) -> dict[str, int]:
        inserted = 0
        duplicates = 0
        for rec in records:
            _, is_new = self.intake(rec)
            if is_new:
                inserted += 1
            else:
                duplicates += 1
        return {"inserted": inserted, "duplicates": duplicates}

    def set_verification_status(
        self,
        record_id: str,
        status: VerificationStatus,
        evidence_note: str | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.conn:
            if evidence_note:
                self.conn.execute(
                    """
                    UPDATE worldwide_discoveries
                    SET verification_status = ?,
                        evidence = evidence || char(10) || ?,
                        updated_at = ?
                    WHERE record_id = ?
                    """,
                    (status, f"[verify] {evidence_note.strip()}", now, record_id),
                )
            else:
                self.conn.execute(
                    """
                    UPDATE worldwide_discoveries
                    SET verification_status = ?, updated_at = ?
                    WHERE record_id = ?
                    """,
                    (status, now, record_id),
                )


def list_discoveries(
    conn: sqlite3.Connection,
    *,
    business_lane: str | None = None,
    country: str | None = None,
    city: str | None = None,
    verification_status: VerificationStatus | None = None,
    limit: int = 100,
) -> list[dict]:
    """Read-only filtered query over worldwide_discoveries."""
    clauses: list[str] = []
    params: list[object] = []

    if business_lane:
        lane = business_lane.strip().lower()
        if lane not in COOP_BUSINESS_LANES:
            raise ValueError(f"Unsupported business_lane: {business_lane!r}")
        clauses.append("business_lane = ?")
        params.append(lane)

    if country:
        clauses.append("LOWER(country) = ?")
        params.append(_clean_loc(country))

    if city:
        clauses.append("LOWER(city) = ?")
        params.append(_clean_loc(city))

    if verification_status:
        clauses.append("verification_status = ?")
        params.append(verification_status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT
            record_id, title, source_url, source_category,
            access_method, country, city, business_lane,
            evidence, verification_status, date_discovered
        FROM worldwide_discoveries
        {where_sql}
        ORDER BY date_discovered DESC, created_at DESC
        LIMIT ?
    """
    params.append(int(limit))
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def summary_counts(conn: sqlite3.Connection) -> dict[str, dict[str, int]]:
    """Return counts grouped by business_lane and verification_status."""
    by_lane = dict(
        conn.execute(
            "SELECT business_lane, COUNT(*) FROM worldwide_discoveries GROUP BY business_lane"
        ).fetchall()
    )
    by_status = dict(
        conn.execute(
            "SELECT verification_status, COUNT(*) FROM worldwide_discoveries GROUP BY verification_status"
        ).fetchall()
    )
    return {"by_lane": by_lane, "by_status": by_status}


def promote_verified_to_candidate(
    conn: sqlite3.Connection,
    record_id: str,
    contact_route: str = "",
) -> dict:
    """
    Bridge a verified_public discovery into a validated Milestone-1 candidate dict.
    Fail-closed: refuses unverified or rejected records, and never marks contacted.
    """
    row = conn.execute(
        """
        SELECT title, source_url, country, city, business_lane,
               evidence, verification_status
        FROM worldwide_discoveries
        WHERE record_id = ?
        """,
        (record_id,),
    ).fetchone()

    if not row:
        raise ValueError(f"Unknown discovery record_id: {record_id!r}")

    title, source_url, country, city, lane, evidence, status = row
    if status != "verified_public":
        raise ValueError(
            f"Cannot promote record {record_id!r} with status {status!r}; "
            "must be 'verified_public'."
        )

    return validate_candidate({
        "name": title,
        "source_url": source_url,
        "country": country,
        "city": city,
        "business_match": lane,
        "fit_evidence": evidence,
        "contact_route": contact_route,
        "unknowns": "Promoted from verified_public discovery; outreach not yet authorized",
    })
