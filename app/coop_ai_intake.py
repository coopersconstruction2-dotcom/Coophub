#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
import re
import sqlite3
from typing import Any, Mapping


@dataclass(frozen=True)
class ClassificationResult:
    is_ai: bool
    status: str
    reason: str


NON_AI_EXCLUSION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:construction|remodel|remodeling|demolition|carpentry|drywall|framing)\b", re.I),
    re.compile(r"\b(?:plumbing|plumber|electrical|electrician|hvac|welding|masonry|roofing)\b", re.I),
    re.compile(r"\b(?:commercial\s+(?:remodel|build|demolition|renovation|trade|trades))\b", re.I),
    re.compile(r"\b(?:on-?site\s+(?:labor|install|installation|repair|crew))\b", re.I),
    re.compile(r"\b(?:general\s+labor|handyman|jobsite|site\s+walkthrough)\b", re.I),
)

AI_INCLUSION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bai\b", re.I),
    re.compile(r"\b(?:llm|llms|gpt|claude|gemini|rlhf|fine-?tun(?:e|ing)|prompt(?:s|\s+engineering)?)\b", re.I),
    re.compile(r"\b(?:model\s+(?:evaluation|eval|grading|ranking|training|alignment)|hallucination|rubric)\b", re.I),
    re.compile(r"\b(?:data\s+(?:annotation|labeling|collection)|ai\s+(?:trainer|training|rater|evaluation))\b", re.I),
    re.compile(r"\b(?:autonomous\s+agent|tool\s+use|benchmark(?:s|\s+eval)?|red-?team(?:ing)?)\b", re.I),
    re.compile(r"\b(?:mlops|machine\s+learning|data\s+(?:architect|scientist|engineer)|automation|python|pipeline)\b", re.I),
)

AI_TRUSTED_SOURCES: frozenset[str] = frozenset(
    {
        "dataannotation",
        "outlier",
        "prolific",
        "cloudresearch",
        "userinterviews",
        "user interviews",
        "remoteok",
        "remote ok",
    }
)


def _normalize_text(record: Mapping[str, Any]) -> str:
    parts: list[str] = []
    for key in (
        "title", "category", "source", "tags", "description", "summary",
        "task_type", "target_key", "payload_json", "assignment_summary",
    ):
        val = record.get(key)
        if val is None:
            continue
        if isinstance(val, (list, tuple, set)):
            parts.extend(str(item) for item in val if item is not None)
        else:
            parts.append(str(val))
    return re.sub(r"\s+", " ", " ".join(parts)).strip().lower()


def classify_intake_record(record: Mapping[str, Any]) -> ClassificationResult:
    text = _normalize_text(record)
    source = str(record.get("source") or "").strip().lower()

    for pattern in NON_AI_EXCLUSION_PATTERNS:
        match = pattern.search(text)
        if match:
            return ClassificationResult(False, "excluded_non_ai", f"excluded:non_ai:{match.group(0).lower()}")

    if "prep_opp_draft.py" in text or str(record.get("target_key") or "").startswith("opportunity:"):
        return ClassificationResult(True, "queued", "included:internal_prep_task")

    if source in AI_TRUSTED_SOURCES:
        return ClassificationResult(True, "queued", f"included:source:{source}")

    for pattern in AI_INCLUSION_PATTERNS:
        match = pattern.search(text)
        if match:
            return ClassificationResult(True, "queued", f"included:ai_term:{match.group(0).lower()}")

    return ClassificationResult(False, "quarantine", "quarantine:no_ai_signal")


def connect_db(db_path: str) -> sqlite3.Connection:
    expanded = os.path.abspath(os.path.expanduser(db_path))
    parent = os.path.dirname(expanded)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(expanded, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {str(r["name"]) for r in rows}


def ensure_schema(conn: sqlite3.Connection, table: str = "queue_tasks") -> None:
    with conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {table} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT '',
                source TEXT DEFAULT '',
                tags TEXT DEFAULT '',
                description TEXT DEFAULT '',
                summary TEXT DEFAULT '',
                score REAL DEFAULT 0.0,
                status TEXT NOT NULL DEFAULT 'quarantine',
                is_ai INTEGER NOT NULL DEFAULT 0,
                intake_reason TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        cols = _table_columns(conn, table)
        migrations = [
            ("category", "TEXT DEFAULT ''"),
            ("source", "TEXT DEFAULT ''"),
            ("tags", "TEXT DEFAULT ''"),
            ("description", "TEXT DEFAULT ''"),
            ("summary", "TEXT DEFAULT ''"),
            ("score", "REAL DEFAULT 0.0"),
            ("status", "TEXT NOT NULL DEFAULT 'quarantine'"),
            ("is_ai", "INTEGER NOT NULL DEFAULT 0"),
            ("intake_reason", "TEXT DEFAULT ''"),
            ("created_at", "TEXT NOT NULL DEFAULT ''"),
            ("updated_at", "TEXT NOT NULL DEFAULT ''"),
        ]
        for col_name, col_def in migrations:
            if col_name not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_ai_ready ON {table} (status, is_ai, score DESC, id ASC)")


def _normalize_tags_for_db(tags: Any) -> str:
    if tags is None:
        return ""
    if isinstance(tags, (list, tuple, set)):
        return ", ".join(str(t).strip() for t in tags if t is not None)
    return str(tags).strip()


def enqueue_task(conn: sqlite3.Connection, record: Mapping[str, Any], score: float = 0.0, table: str = "queue_tasks") -> int:
    ensure_schema(conn, table=table)
    res = classify_intake_record(record)
    with conn:
        cur = conn.execute(
            f"""
            INSERT INTO {table} (
                title, category, source, tags, description, summary,
                score, status, is_ai, intake_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(record.get("title") or "").strip(),
                str(record.get("category") or "").strip(),
                str(record.get("source") or "").strip(),
                _normalize_tags_for_db(record.get("tags")),
                str(record.get("description") or "").strip(),
                str(record.get("summary") or "").strip(),
                float(score),
                res.status,
                1 if res.is_ai else 0,
                res.reason,
            ),
        )
    return int(cur.lastrowid)


def claim_next_ai_task(conn: sqlite3.Connection, min_score: float = 0.0, table: str = "queue_tasks") -> dict[str, Any] | None:
    ensure_schema(conn, table=table)
    conn.row_factory = sqlite3.Row
    with conn:
        row = conn.execute(
            f"""
            SELECT * FROM {table}
            WHERE status = 'queued' AND is_ai = 1 AND COALESCE(score, 0.0) >= ?
            ORDER BY COALESCE(score, 0.0) DESC, id ASC
            LIMIT 1
            """,
            (float(min_score),),
        ).fetchone()
        if row is None:
            return None
        updated = conn.execute(
            f"UPDATE {table} SET status = 'running', updated_at = datetime('now') WHERE id = ? AND status = 'queued' AND is_ai = 1",
            (row["id"],),
        )
        if updated.rowcount == 0:
            return None
    claimed = dict(row)
    claimed["status"] = "running"
    return claimed



def _enrich_record_from_opp(conn: sqlite3.Connection, rec: dict[str, Any]) -> dict[str, Any]:
    target = str(rec.get("target_key") or "").strip()
    if target.startswith("opportunity:"):
        opp_id_str = target.split(":", 1)[1].strip()
        if opp_id_str.isdigit():
            opp_cols = _table_columns(conn, "opportunities")
            want = [c for c in ("title", "source", "assignment_summary", "draft_output", "status") if c in opp_cols]
            if want:
                row = conn.execute(
                    f"SELECT {', '.join(want)} FROM opportunities WHERE id = ?",
                    (int(opp_id_str),),
                ).fetchone()
                if row is not None:
                    for col in want:
                        if not rec.get(col) and row[col] is not None:
                            rec[col] = row[col]
    return rec


def dry_run_table(conn: sqlite3.Connection, table: str = "queue_tasks", limit: int = 50) -> list[dict[str, Any]]:
    cols = _table_columns(conn, table)
    select_cols = [c for c in ("id", "title", "category", "source", "tags", "description", "summary", "task_type", "target_key", "payload_json", "status") if c in cols]
    rows = conn.execute(f"SELECT {', '.join(select_cols)} FROM {table} ORDER BY id ASC LIMIT ?", (int(limit),)).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        rec = _enrich_record_from_opp(conn, {k: r[k] for k in select_cols if k != "id"})
        res = classify_intake_record(rec)
        out.append({
            "id": r["id"],
            "title": r["title"] if "title" in r.keys() else "",
            "current_status": r["status"] if "status" in r.keys() else "",
            "new_status": res.status,
            "is_ai": int(res.is_ai),
            "reason": res.reason,
        })
    return out


def backfill_table(conn: sqlite3.Connection, table: str = "queue_tasks") -> dict[str, int]:
    ensure_schema(conn, table=table)
    cols = _table_columns(conn, table)
    fetch_cols = [c for c in ("id", "title", "category", "source", "tags", "description", "summary", "task_type", "target_key", "payload_json", "status") if c in cols]
    rows = conn.execute(f"SELECT {', '.join(fetch_cols)} FROM {table}").fetchall()
    counts = {"queued": 0, "excluded_non_ai": 0, "quarantine": 0, "preserved_active_or_done": 0}
    with conn:
        for r in rows:
            rec = _enrich_record_from_opp(conn, {k: r[k] for k in fetch_cols if k not in ("id", "status")})
            res = classify_intake_record(rec)
            cur_status = str(r["status"] or "") if "status" in r.keys() else ""
            if cur_status in ("running", "done", "failed"):
                conn.execute(
                    f"UPDATE {table} SET is_ai = ?, intake_reason = ?, updated_at = datetime('now') WHERE id = ?",
                    (1 if res.is_ai else 0, res.reason, r["id"]),
                )
                counts["preserved_active_or_done"] += 1
            else:
                conn.execute(
                    f"UPDATE {table} SET is_ai = ?, intake_reason = ?, status = ?, updated_at = datetime('now') WHERE id = ?",
                    (1 if res.is_ai else 0, res.reason, res.status, r["id"]),
                )
                counts[res.status] = counts.get(res.status, 0) + 1
    return counts


def _run_self_test() -> None:
    samples = [
        {"title": "LLM Rubric Evaluation & Prompt Ranking", "source": "DataAnnotation", "category": "ai_eval"},
        {"title": "Commercial Demolition & Drywall Remodel", "source": "local_lead", "category": "construction"},
        {"title": "AI Smart Home Thermostat Installation", "source": "local_lead", "category": "electrical"},
        {"title": "Weekly Client Check-In Notes", "source": "manual", "category": "general"},
    ]
    for s in samples:
        print(json.dumps({"title": s["title"], **classify_intake_record(s).__dict__}))


def main() -> None:
    parser = argparse.ArgumentParser(description="Coop AI intake filter & SQLite queue helper")
    parser.add_argument("--db", default=os.environ.get("COOP_DB", "~/coop/coop.db"))
    parser.add_argument("--table", default="queue_tasks")
    parser.add_argument("--init-db", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backfill", action="store_true")
    parser.add_argument("--claim-next", action="store_true")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        _run_self_test()
        return

    conn = connect_db(args.db)
    try:
        if args.init_db:
            ensure_schema(conn, table=args.table)
            print(f"Schema ready on {os.path.abspath(os.path.expanduser(args.db))} ({args.table})")
        if args.dry_run:
            for item in dry_run_table(conn, table=args.table, limit=args.limit):
                print(json.dumps(item))
        if args.backfill:
            print(json.dumps(backfill_table(conn, table=args.table)))
        if args.claim_next:
            print(json.dumps(claim_next_ai_task(conn, table=args.table), default=str))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
