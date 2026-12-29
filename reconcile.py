#!/usr/bin/env python3
"""Summarize and export Coop ledger entries for reconciliation."""

import argparse
import csv
import io
import json
import sqlite3
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile coop.sqlite3 ledger.")
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    parser.add_argument("--tenant-id", default="coop_primary")
    parser.add_argument("--format", choices=["table", "json", "csv"], default="table")
    parser.add_argument("--out", type=Path, help="Optional output file path.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
              rail,
              status,
              COUNT(*) AS tx_count,
              ROUND(SUM(gross_amount), 2) AS gross_total,
              ROUND(SUM(fee_amount), 2) AS fee_total,
              ROUND(SUM(net_amount), 2) AS net_total
            FROM ledger_entries
            WHERE tenant_id = ?
            GROUP BY rail, status
            ORDER BY rail, status
            """,
            (args.tenant_id,),
        ).fetchall()
    finally:
        conn.close()

    data = [dict(r) for r in rows]

    if args.format == "json":
        rendered = json.dumps(data, indent=2) + "\n"
    elif args.format == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=["rail", "status", "tx_count", "gross_total", "fee_total", "net_total"],
        )
        writer.writeheader()
        writer.writerows(data)
        rendered = buf.getvalue()
    else:
        lines = [
            f"{'RAIL':12} {'STATUS':22} {'TX':>4} {'GROSS':>10} {'FEES':>9} {'NET':>10}",
            "-" * 74,
        ]
        for r in data:
            lines.append(
                f"{r['rail']:12} {r['status']:22} {r['tx_count']:>4} "
                f"{r['gross_total']:>10.2f} {r['fee_total']:>9.2f} {r['net_total']:>10.2f}"
            )
        rendered = "\n".join(lines) + "\n"

    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
