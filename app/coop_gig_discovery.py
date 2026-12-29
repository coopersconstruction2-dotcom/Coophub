#!/usr/bin/env python3
"""Coop public-page discovery compatibility restoration.

Reads allowlisted public HTTPS landing pages only. It does not sign in, apply,
submit forms, send messages, solve CAPTCHAs, or handle payments. Results are
research candidates only; page text is not proof of task availability or pay.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_CATALOG = Path(__file__).with_name("gig_platform_catalog.json")
DB = Path(os.environ.get("COOP_GIG_DB", str(Path.home() / ".coop" / "gig_tracker.sqlite3")))

# Narrow HTTPS host allowlist. The bridge separately applies Coop's existing
# coop_work_driver.validate_url policy before importing candidates.
ALLOWED = {
    "earnie.online", "www.earnie.online",
    "prolific.com", "www.prolific.com",
    "usertesting.com", "www.usertesting.com",
    "outlier.ai", "www.outlier.ai",
    "dataannotation.tech", "www.dataannotation.tech",
    "appen.com", "www.appen.com",
    "cloudresearch.com", "www.cloudresearch.com",
    "connect.cloudresearch.com",
}

KEYWORDS = {
    "task_work": (
        ("task", 3), ("microtask", 4), ("data annotation", 4),
        ("ai training", 4), ("transcription", 3), ("labeling", 3),
        ("user research", 2), ("study", 1), ("freelance", 2), ("remote", 1),
    ),
    "payout_signals": (
        ("paypal", 2), ("weekly payment", 2), ("paid", 1),
        ("payout", 2), ("payment", 1),
    ),
    "friction": (
        ("waitlist", -2), ("not available in your country", -5),
        ("currently unavailable", -3), ("bank account required", -4),
    ),
}


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.title = []
        self.in_title = False
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip:
            self.skip -= 1
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.skip:
            return
        value = " ".join(data.split())
        if value:
            self.parts.append(value)
            if self.in_title:
                self.title.append(value)


def validate(url):
    parsed = urlparse(str(url))
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Only HTTPS URLs are allowed")
    if parsed.hostname.lower() not in ALLOWED:
        raise ValueError("Domain not allowlisted: " + str(parsed.hostname))
    if parsed.username or parsed.password:
        raise ValueError("Credential-bearing URLs are forbidden")
    return str(url)


def fetch(url, timeout=12):
    validate(url)
    request = Request(
        url,
        headers={"User-Agent": "CoopPublicGigDiscovery/1.1 (read-only public-page inspection)"},
    )
    with urlopen(request, timeout=timeout) as response:
        final_url = response.geturl()
        validate(final_url)
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type.lower():
            raise ValueError("Page is not HTML; skipped")
        raw = response.read(1_000_000).decode(
            response.headers.get_content_charset() or "utf-8", "replace"
        )
    parser = TextParser()
    parser.feed(raw)
    return final_url, " ".join(parser.title).strip(), " ".join(parser.parts)[:30000]


def score(title, body, profile):
    text = (str(title) + " " + str(body)).lower()
    points = 0
    reasons = []
    for group, entries in KEYWORDS.items():
        for phrase, value in entries:
            if phrase in text:
                points += value
                if value > 0:
                    reasons.append(f"Public page mentions {phrase!r} ({value:+d})")
                else:
                    reasons.append(f"Potential friction signal {phrase!r} ({value})")
    if profile.get("avoid_bank_required", True) and (
        "bank account required" in text or "bank transfer only" in text
    ):
        points -= 5
        reasons.append("Conflicts with preference to avoid bank-required work (-5)")
    if profile.get("prefer_paypal", True) and "paypal" in text:
        points += 2
        reasons.append("PayPal mentioned (+2); payout terms still need review")
    if "cash app" in text:
        points += 2
        reasons.append("Cash App mentioned (+2); verify directly before relying on it")
    tier = (
        "A_REVIEW_FIRST" if points >= 12
        else "B_REVIEW" if points >= 6
        else "C_LOW_EVIDENCE"
    )
    return points, tier, reasons



def classify_payment(text):
    """Classify public payment wording; never treat it as payout proof."""
    import re

    value = " ".join(str(text or "").lower().split())

    bank_patterns = (
        r"\bbank account\b.{0,40}\b(required|necessary)\b",
        r"\bbank account is required\b",
        r"\bbank account required\b",
        r"\bbank transfer only\b",
        r"\bdirect deposit only\b",
        r"\bdirect deposit required\b",
    )

    if any(re.search(pattern, value) for pattern in bank_patterns):
        return "BANK_REQUIRED"

    gift_card_only = (
        re.search(r"\bgift cards?\b.{0,30}\b(only|exclusively)\b", value)
        or re.search(r"\b(only|exclusively)\b.{0,30}\bgift cards?\b", value)
    )
    if gift_card_only:
        return "NON_CASH"

    if "cash app" in value:
        return "MANUAL_REVIEW"

    paypal_confirmed = (
        re.search(
            r"\b(payments?|payouts?)\s+(?:are\s+)?"
            r"(?:sent|paid|made|issued|processed|transferred)\s+"
            r"(?:(?:exclusively|only)\s+)?"
            r"(?:through|via|by)\s+paypal\b",
            value,
        )
        or re.search(
            r"\bpaypal\s+is\s+(?:the\s+)?only\s+"
            r"(?:payment|payout)\s+method\b",
            value,
        )
    )

    if paypal_confirmed:
        return "PAYPAL_CONFIRMED"

    if "paypal" in value:
        return "UNKNOWN_REVIEW"

    return "UNKNOWN"


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=5000")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS opportunities (
            id INTEGER PRIMARY KEY,
            platform TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'found',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS payouts (
            id INTEGER PRIMARY KEY,
            opportunity_id INTEGER,
            amount_cents INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            destination TEXT NOT NULL,
            confirmed_at TEXT NOT NULL,
            evidence_note TEXT NOT NULL,
            FOREIGN KEY(opportunity_id) REFERENCES opportunities(id)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS gig_discovery (
            id INTEGER PRIMARY KEY,
            platform TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            page_title TEXT NOT NULL,
            score INTEGER NOT NULL,
            tier TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            http_status TEXT NOT NULL
        )"""
    )
    connection.commit()
    return connection


def run(catalog_path, output_json=None, delay=1.0):
    catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    if not isinstance(catalog, list):
        raise ValueError("Catalog must be a JSON list")
    results = []
    connection = connect()
    try:
        for item in catalog:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            url = str(item.get("url", "")).strip()
            if not name or not url:
                continue
            checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                final_url, title, body = fetch(url)
                points, tier, reasons = score(title, body, item.get("profile", {}))
                status = "fetched"
                notes = (
                    "Public-page discovery only; review eligibility, task availability, "
                    "rate, payment method, and terms. Evidence: " + "; ".join(reasons[:8])
                )
                with connection:
                    connection.execute(
                        """INSERT OR IGNORE INTO opportunities
                           (platform,title,url,notes,created_at,updated_at)
                           VALUES(?,?,?,?,?,?)""",
                        (name, title or name, final_url, notes, checked, checked),
                    )
                    connection.execute(
                        """INSERT INTO gig_discovery
                           (platform,url,page_title,score,tier,evidence_json,checked_at,http_status)
                           VALUES(?,?,?,?,?,?,?,?)
                           ON CONFLICT(url) DO UPDATE SET
                             page_title=excluded.page_title,
                             score=excluded.score,
                             tier=excluded.tier,
                             evidence_json=excluded.evidence_json,
                             checked_at=excluded.checked_at,
                             http_status=excluded.http_status""",
                        (name, final_url, title, points, tier, json.dumps(reasons), checked, status),
                    )
                results.append({
                    "platform": name, "url": final_url, "title": title,
                    "score": points, "tier": tier, "status": status,
                    "reasons": reasons,
                    "note": "Candidate only; no task or earnings confirmed.",
                })
            except Exception as exc:
                results.append({
                    "platform": name, "url": url, "status": "error",
                    "error": f"{type(exc).__name__}: {exc}",
                    "note": "No candidate scored; inspect error manually.",
                })
            time.sleep(max(0, min(float(delay), 5)))
    finally:
        connection.close()

    results.sort(key=lambda row: (row.get("score", -999), row["platform"]), reverse=True)
    if output_json:
        Path(output_json).write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    for row in results:
        print(
            f"{row.get('tier', 'ERROR')} | {row.get('score', '-')} | "
            f"{row['platform']} | {row['status']} | {row['url']}"
        )
        if row.get("error"):
            print("  ERROR:", row["error"])
        for reason in row.get("reasons", [])[:4]:
            print("  -", reason)
        print("  Candidate only; no task or earnings confirmed.")
    print(f"\nSaved public-page discovery results to {DB}. Owner-confirmed payout ledger remains separate.")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    parser.add_argument("--output-json", default="gig_discovery_results.json")
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args(argv)
    try:
        run(args.catalog, args.output_json, args.delay)
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
