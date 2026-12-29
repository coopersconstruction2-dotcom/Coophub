import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    db_path = Path.home() / "coop_work_ledger.db"
    outbox_dir = Path.home() / "coop" / "outbox"
    outbox_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if not db_path.exists():
        print("Ledger DB not found:", db_path)
        return

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM opportunities WHERE draft_output != '' ORDER BY id DESC"
        ).fetchall()

    for row in rows:
        opp_id = row["id"]
        title = str(row["title"])
        source = str(row["source"])
        status = str(row["status"])
        approved = row["approved_by_user"]
        draft = str(row["draft_output"])

        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", title.lower()).strip("-") or f"opp-{opp_id}"
        out_file = outbox_dir / f"prep-{opp_id}-{slug}_{stamp}.md"
        lines = [
            f"# Opportunity Brief #{opp_id}: {title}",
            "",
            f"- **Source:** {source}",
            f"- **Status:** {status} (approved_by_user={approved})",
            "",
            "## Prepared Draft",
            "",
            draft,
            "",
        ]
        out_file.write_text("\n".join(lines), encoding="utf-8")
        print("Exported:", out_file)


if __name__ == "__main__":
    main()
