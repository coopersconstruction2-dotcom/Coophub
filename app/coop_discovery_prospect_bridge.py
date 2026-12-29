#!/usr/bin/env python3
"""Safely import public discovery candidates and track real paid status in Coop prospects."""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

APP = Path(__file__).resolve().parent
DB = Path(os.environ.get("COOP_WORKER_DATABASE", str(APP / "coop.sqlite3")))
ALLOWED_RAILS = {"cash_app", "paypal", "echeck", ""}


def normalize_url(value):
    try:
        p = urlsplit(str(value).strip())
        if p.scheme.lower() != "https" or not p.hostname:
            return ""
        return urlunsplit((
            "https",
            p.netloc.lower(),
            p.path.rstrip("/") or "/",
            p.query,
            "",
        ))
    except Exception:
        return ""


def load_candidates(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Results file must contain a JSON list.")
    candidates = []
    for item in data:
        if not isinstance(item, dict):
            continue
        status = item.get("status")
        if status is not None and status != "fetched":
            continue
        platform = str(item.get("platform", "")).strip()
        title = str(item.get("title") or platform).strip()
        url = normalize_url(item.get("url", ""))
        rail = str(item.get("payment_rail", "")).strip().lower()
        if rail not in ALLOWED_RAILS:
            rail = ""
        offer = str(item.get("offer") or item.get("category") or "").strip()
        amount = item.get("quoted_amount") if item.get("quoted_amount") not in ("", None) else item.get("expected_payout", "")
        reasons = item.get("reasons")
        if not isinstance(reasons, list):
            reasons = [str(item.get("notes", "")).strip()] if str(item.get("notes", "")).strip() else []
        if platform and title and url:
            candidates.append({
                "platform": platform,
                "title": title,
                "url": url,
                "score": item.get("score"),
                "tier": item.get("tier", ""),
                "reasons": reasons,
                "offer": offer,
                "quoted_amount": amount,
                "payment_rail": rail,
            })
    return candidates



def cmd_sync(args):
    candidates = load_candidates(args.results)
    if not DB.is_file():
        raise FileNotFoundError(f"Main Coop database not found: {DB}")

    if not args.apply:
        uri = DB.resolve().as_uri() + "?mode=ro"
        db = sqlite3.connect(uri, uri=True)
    else:
        db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row

    inserted = 0
    skipped = 0

    try:
        columns = {
            row["name"] for row in db.execute('PRAGMA table_info("prospects")')
        }
        required = {
            "name", "website", "source_url", "contact_route",
            "fit_evidence", "unknowns", "status",
            "already_contacted", "paid_buyer_confirmed",
            "score", "tier", "last_updated",
        }
        if not required.issubset(columns):
            raise RuntimeError("Existing prospects schema is incompatible.")

        existing = db.execute(
            "SELECT name, website, source_url FROM prospects"
        ).fetchall()
        names = {str(r["name"] or "").casefold() for r in existing}
        urls = set()
        for row in existing:
            for field in ("website", "source_url"):
                normalized = normalize_url(row[field])
                if normalized:
                    urls.add(normalized)

        print("Mode:", "APPLY" if args.apply else "PREVIEW")
        print("Candidates read:", len(candidates))

        for item in candidates:
            name = f'{item["platform"]} — {item["title"]}'
            url = item["url"]
            if name.casefold() in names or url in urls:
                print("SKIP duplicate:", name, url)
                skipped += 1
                continue

            reasons = item["reasons"]
            if not isinstance(reasons, list):
                reasons = []

            offer_note = item["offer"] or "UNSPECIFIED — define concrete paid offer before outreach."
            rail_note = item["payment_rail"] or "cash_app / paypal / echeck (confirm with buyer)"
            amt_note = f"${item['quoted_amount']}" if item["quoted_amount"] not in ("", None) else "unquoted"

            evidence = (
                "PUBLIC-PAGE DISCOVERY. "
                f'Platform: {item["platform"]}. '
                f'Page title: {item["title"]}. '
                f"Offer: {offer_note}. "
                f"Quote: {amt_note}. "
                f"Preferred rail: {rail_note}. "
                f'Source score: {item["score"]}. '
                f'Source tier: {item["tier"]}. '
                "Page signals: " + "; ".join(map(str, reasons[:8]))
            )
            unknowns = (
                "Buyer commitment, scope agreement, and cleared payment receipt "
                "must be confirmed by owner before counting revenue."
            )

            print("NEW CANDIDATE:", name, url)
            if args.apply:
                db.execute(
                    """
                    INSERT INTO prospects (
                        name, website, source_url, contact_route,
                        fit_evidence, unknowns, status,
                        already_contacted, paid_buyer_confirmed,
                        score, tier, last_updated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, datetime('now'))
                    """,
                    (
                        name, url, url, "",
                        evidence, unknowns, "outreach_ready",
                        "C_LOW_EVIDENCE",
                    ),
                )
                inserted += 1
                names.add(name.casefold())
                urls.add(url)

        if args.apply:
            db.commit()
            print("Database inserts committed:", inserted)
        else:
            print("PREVIEW ONLY: no database changes made.")

        print("Duplicates skipped:", skipped)
        print("Existing database:", DB)
        return 0
    except Exception:
        if args.apply:
            db.rollback()
        raise
    finally:
        db.close()


def cmd_confirm_paid(args):
    if not DB.is_file():
        raise FileNotFoundError(f"Main Coop database not found: {DB}")
    tx_ref = args.tx_ref.strip()
    if not tx_ref:
        raise ValueError("--tx-ref is required to mark a prospect as paid.")

    db = sqlite3.connect(DB)
    try:
        cur = db.execute(
            """
            UPDATE prospects
            SET paid_buyer_confirmed = 1,
                status = 'paid_confirmed',
                unknowns = ?,
                last_updated = datetime('now')
            WHERE lower(name) = lower(?)
            """,
            (f"Verified payment tx_ref: {tx_ref} (rail: {args.rail})", args.name.strip()),
        )
        db.commit()
        if cur.rowcount == 0:
            print("No matching prospect found for:", args.name)
            return 1
        print(f"Updated {cur.rowcount} prospect(s) to paid_confirmed (tx_ref={tx_ref}).")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    sync = sub.add_parser("sync")
    sync.add_argument("--results", required=True)
    sync.add_argument("--apply", action="store_true")

    paid = sub.add_parser("confirm-paid")
    paid.add_argument("--name", required=True)
    paid.add_argument("--tx-ref", required=True)
    paid.add_argument("--rail", default="cash_app", choices=["cash_app", "paypal", "echeck"])

    args = parser.parse_args()
    if args.command == "sync":
        return cmd_sync(args)
    if args.command == "confirm-paid":
        return cmd_confirm_paid(args)
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("BRIDGE ERROR:", type(exc).__name__, str(exc), file=sys.stderr)
        raise SystemExit(2)
