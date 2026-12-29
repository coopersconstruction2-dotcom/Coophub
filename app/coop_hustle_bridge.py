#!/usr/bin/env python3
"""Bridge real_leads.db into ~/coop/app/coop.sqlite3: open/read, draft, and export readable packets."""
import argparse
import html
import re
import sqlite3
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coop as core

LEADS_DB = Path.home() / "coop" / "real_leads.db"
PACKETS_DIR = Path.home() / "coop" / "output" / "work_packets"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def slugify(value: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return clean[:50] or "opportunity"


def fetch_page_snippet(url: str, timeout: int = 8) -> str:
    if not url or not url.startswith(("http://", "https://")):
        return "No valid HTTP(S) URL provided."
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) CoopHustleBridge/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(35000).decode("utf-8", errors="ignore")
        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
        page_title = re.sub(r"\s+", " ", html.unescape(title_m.group(1))).strip() if title_m else ""
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", html.unescape(text)).strip()
        snippet = text[:700] if text else "Page fetched with no plain-text body extracted."
        return f"Title: {page_title or 'N/A'} | Snippet: {snippet}"
    except Exception as exc:
        return f"Fetch fallback ({type(exc).__name__}): {exc}"


def write_work_packet(lead_id, prospect_id, title, company, url, tags, read_summary, body) -> Path:
    PACKETS_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"lead_{slugify(str(lead_id))}_p{prospect_id}_{slugify(company)}.md"
    packet_path = PACKETS_DIR / fname
    content = (
        f"# Work Packet: {title}\n"
        f"- **Company / Buyer:** {company}\n"
        f"- **Prospect ID:** {prospect_id}\n"
        f"- **Source Lead ID:** {lead_id}\n"
        f"- **Source URL:** {url}\n"
        f"- **Tags:** {tags}\n"
        f"- **Generated (UTC):** {now_iso()}\n"
        f"- **Approval Gate:** Draft Only — Requires Owner Approval Before External Outreach or Submission\n\n"
        f"## Read Summary\n{read_summary}\n\n"
        f"## Drafted Response / Action Plan\n{body}\n"
    )
    packet_path.write_text(content, encoding="utf-8")
    return packet_path


def process_leads(limit: int = 20, dry_run: bool = False) -> None:
    core.cipher()
    core.init()
    if not LEADS_DB.exists():
        print(f"Missing leads DB: {LEADS_DB}")
        return

    leads_conn = sqlite3.connect(str(LEADS_DB))
    leads_conn.row_factory = sqlite3.Row
    rows = leads_conn.execute(
        "SELECT id, title, company, url, tags, status FROM leads WHERE status = 'new' ORDER BY rowid ASC LIMIT ?",
        (limit,),
    ).fetchall()

    if not rows:
        print("No 'new' leads found in real_leads.db.")
        leads_conn.close()
        return

    for lead in rows:
        lead_id = lead["id"]
        title = (lead["title"] or "Opportunity").strip()
        company = (lead["company"] or "Unknown Buyer").strip()
        url = (lead["url"] or "").strip()
        tags = (lead["tags"] or "").strip()

        print(f"[OPEN/READ] Lead {lead_id}: {title} @ {company}")
        read_summary = fetch_page_snippet(url)
        prospect_name = f"{company} — {title}"[:120]
        fit_note = f"Source lead_id={lead_id}; tags={tags}; read={read_summary[:350]}"
        unknowns_note = "Verify exact pay/contract terms, application/proposal requirements, and owner approval before outreach."

        subject = f"Proposal / Application Interest: {title} ({company})"
        body = (
            f"Opportunity: {title}\n"
            f"Company/Buyer: {company}\n"
            f"Source URL: {url}\n"
            f"Tags: {tags}\n"
            f"Read Summary: {read_summary}\n\n"
            f"Action Plan (Draft Only - Requires Owner Approval Before Sending):\n"
            f"1. Confirm compensation/budget/contract scope and fit (Dallas, TX / Central Time).\n"
            f"2. Tailor Python/SQLite/automation, research/evaluation, or commercial/operations proof points.\n"
            f"3. Submit or send only after explicit owner review."
        )

        if dry_run:
            print(f"[DRY-RUN] Would process '{prospect_name}' and write packet.")
            continue

        ts = now_iso()
        with core.connect() as app_conn:
            existing = app_conn.execute(
                "SELECT id FROM prospects WHERE lower(name) = lower(?)",
                (prospect_name,),
            ).fetchone()
            if existing:
                prospect_id = existing["id"]
                app_conn.execute(
                    """UPDATE prospects
                       SET website = COALESCE(NULLIF(?, ''), website),
                           source_url = COALESCE(NULLIF(?, ''), source_url),
                           fit_evidence = ?,
                           unknowns = ?,
                           status = 'researched_draft_ready',
                           last_updated = ?
                       WHERE id = ?""",
                    (url, url, fit_note, unknowns_note, ts, prospect_id),
                )
            else:
                cur = app_conn.execute(
                    """INSERT INTO prospects
                       (name, website, source_url, contact_route, fit_evidence, unknowns, status, already_contacted, paid_buyer_confirmed, score, tier, last_updated)
                       VALUES (?, ?, ?, NULL, ?, ?, 'researched_draft_ready', 0, 0, 25.0, 'A_ACTIVE', ?)""",
                    (prospect_name, url, url, fit_note, unknowns_note, ts),
                )
                prospect_id = cur.lastrowid

            app_conn.execute(
                """INSERT INTO drafts (prospect_id, channel, recipient, subject, body, status, created_at)
                   VALUES (?, 'application_or_outreach', ?, ?, ?, 'draft_only', ?)""",
                (prospect_id, url or company, core.encrypt(subject), core.encrypt(body), ts),
            )

        packet_path = write_work_packet(lead_id, prospect_id, title, company, url, tags, read_summary, body)
        leads_conn.execute("UPDATE leads SET status = 'drafted' WHERE id = ?", (lead_id,))
        leads_conn.commit()
        print(f"[DONE] Prospect #{prospect_id} | Packet: {packet_path.name} | Lead -> 'drafted'")

    leads_conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Read real leads, stage drafts, and export work packets.")
    parser.add_argument("--limit", type=int, default=20, help="Max 'new' leads to process (default: 20)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing changes")
    args = parser.parse_args()
    process_leads(limit=args.limit, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
