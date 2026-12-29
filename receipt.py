#!/usr/bin/env python3
"""Generate a Markdown receipt for a Coop ledger invoice or settlement_ref."""

import argparse
import sqlite3
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a Markdown receipt from coop.sqlite3.")
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    parser.add_argument("--tenant-id", default="coop_primary")
    parser.add_argument("--invoice-id", required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT l.*, t.owner_name
            FROM ledger_entries l
            JOIN tenants t ON t.tenant_id = l.tenant_id
            WHERE l.tenant_id = ? AND l.invoice_id = ?
            ORDER BY l.id DESC
            LIMIT 1
            """,
            (args.tenant_id, args.invoice_id),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise SystemExit(f"No entry found for tenant={args.tenant_id} invoice_id={args.invoice_id}")

    md = (
        f"# Coop Settlement Receipt\n\n"
        f"- **Owner:** {row['owner_name']}\n"
        f"- **Tenant:** `{row['tenant_id']}`\n"
        f"- **Invoice:** `{row['invoice_id']}`\n"
        f"- **Rail:** `{row['rail']}`\n"
        f"- **Status:** `{row['status']}`\n"
        f"- **Settlement Ref:** `{row['settlement_ref'] or 'N/A'}`\n"
        f"- **Gross:** ${row['gross_amount']:.2f}\n"
        f"- **Fees:** ${row['fee_amount']:.2f}\n"
        f"- **Net:** ${row['net_amount']:.2f}\n"
        f"- **Verified At:** {row['verified_at'] or 'Pending'}\n"
        f"- **Notes:** {row['notes'] or ''}\n"
    )

    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(md, end="")


if __name__ == "__main__":
    main()
