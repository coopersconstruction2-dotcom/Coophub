import re
import sqlite3
import sys

DB_PATH = "/data/data/com.termux/files/home/coop_work_ledger.db"

BLOCKED_PATTERNS = [
    r"\buk only\b",
    r"\bunited kingdom\b",
    r"\bcardiff\b",
    r"\bin india\b",
    r"\basia only\b",
    r"\beurope only\b",
    r"must be located in (?!texas|tx|the us|the united states|usa)[a-z\s]+",
]

TECH_KEYWORDS = [
    "python", "sql", "sqlite", "azure", "aws", "fabric", "databricks",
    "snowflake", "kafka", "ansible", "docker", "kubernetes", "grafana",
    "zabbix", "rest", "api", "mlops", "machine learning", "nlp", "pytorch",
    "scikit-learn", "pandas", "numpy", "ci/cd", "git", "linux", "automation"
]


def safe_col(row: sqlite3.Row, name: str) -> str:
    if name not in row.keys():
        return ""
    val = row[name]
    return "" if val is None else str(val)


def check_location_eligibility(text: str) -> tuple[bool, str]:
    lower = text.lower()
    for pattern in BLOCKED_PATTERNS:
        match = re.search(pattern, lower)
        if match:
            return False, f"Blocked location rule matched: '{match.group(0)}'"
    return True, "Eligible (US/Global Remote)"


def extract_skills(text: str) -> list[str]:
    lower = text.lower()
    found = [kw for kw in TECH_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", lower)]
    return found[:8] if found else ["Python", "SQL", "Workflow Automation"]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 prep_opp_draft.py <opportunity_id>")

    opp_id = int(sys.argv[1])
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    row = conn.execute("SELECT * FROM opportunities WHERE id = ?", (opp_id,)).fetchone()
    if not row:
        sys.exit(f"Opportunity #{opp_id} not found.")

    title = safe_col(row, "title")
    source = safe_col(row, "source")
    summary = safe_col(row, "assignment_summary")
    raw_text = f"{title} {source} {summary}".strip()

    eligible, loc_reason = check_location_eligibility(raw_text)

    if not eligible:
        msg = f"AUTO-REJECTED: {loc_reason}"
        with conn:
            conn.execute(
                """
                UPDATE opportunities
                SET status = 'rejected_location',
                    draft_output = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (msg, opp_id),
            )
        print(f"#{opp_id} auto-rejected: {loc_reason}")
        return

    matched_skills = extract_skills(raw_text)
    skills_str = ", ".join(matched_skills)

    brief = (
        f"=== COOP PREP BRIEF: #{opp_id} — {title} ===\n"
        f"Source: {source or 'N/A'}\n"
        f"Eligibility: {loc_reason}\n"
        f"Detected Stack: {skills_str}\n\n"
        f"Tailored Outreach Angle:\n"
        f"- Highlight local-first Python/SQLite automation architecture and production scripting.\n"
        f"- Directly address experience with: {skills_str}.\n"
        f"- Guardrail: Verify application portal questions before setting status='submitted'.\n"
    )

    with conn:
        conn.execute(
            """
            UPDATE opportunities
            SET draft_output = ?,
                status = 'ready_for_review',
                updated_at = datetime('now')
            WHERE id = ?
            """,
            (brief, opp_id),
        )
    print(f"#{opp_id} brief generated ({len(matched_skills)} skills matched).")


if __name__ == "__main__":
    main()
