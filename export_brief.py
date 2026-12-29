import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: export_brief.py <opportunity_id>")

    opp_id = int(sys.argv[1])
    db_path = Path.home() / "coop_work_ledger.db"
    outbox_dir = Path.home() / "coop" / "outbox"
    outbox_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM opportunities WHERE id = ?", (opp_id,)).fetchone()

    if not row:
        raise SystemExit(f"Opportunity #{opp_id} not found.")

    opp_id_val = row["id"]
    title = str(row["title"])
    source = str(row["source"])
    status = str(row["status"])
    approved = row["approved_by_user"]
    draft = str(row["draft_output"] or "(No draft_output generated yet)")

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", title.lower()).strip("-") or f"opp-{opp_id}"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = outbox_dir / f"prep-{opp_id}-{slug}_{stamp}.md"

    content = "\n".join([
        f"# Opportunity Brief #{opp_id_val}: {title}",
        "",
        f"- **Source:** {source}",
        f"- **Status:** {status} (approved_by_user={approved})",
        f"- **Exported (UTC):** {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Prepared Draft",
        "",
        draft,
        "",
    ])
    out_file.write_text(content, encoding="utf-8")
    print("Exported:", out_file)


if __name__ == "__main__":
    main()
