import csv
import json
import sqlite3
import sys


def get_report(db_path: str = "coop.sqlite3") -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT
            p.partner_id,
            p.name,
            p.channel,
            p.payout_rail,
            p.status AS partner_status,
            o.code AS promo_code,
            COALESCE(o.commission_bps, 1000) AS commission_bps,
            COALESCE(e.conversions_cents, 0) AS gross_cents,
            COALESCE(e.clawbacks_cents, 0) AS clawback_cents,
            COALESCE(pr.proposals_count, 0) AS proposals_count,
            COALESCE(pr.proposed_commission_cents, 0) AS proposed_commission_cents
        FROM partners p
        LEFT JOIN partner_offers o
            ON o.partner_id = p.partner_id AND o.active = 1
        LEFT JOIN (
            SELECT
                partner_id,
                SUM(CASE WHEN touch_type = 'conversion' THEN value_cents ELSE 0 END) AS conversions_cents,
                SUM(CASE WHEN touch_type = 'clawback' THEN value_cents ELSE 0 END) AS clawbacks_cents
            FROM attribution_events
            GROUP BY partner_id
        ) e ON e.partner_id = p.partner_id
        LEFT JOIN (
            SELECT
                partner_id,
                COUNT(*) AS proposals_count,
                SUM(commission_cents) AS proposed_commission_cents
            FROM partner_payout_proposals
            GROUP BY partner_id
        ) pr ON pr.partner_id = p.partner_id
        ORDER BY p.partner_id
        """
    ).fetchall()

    out = []
    for r in rows:
        gross = int(r["gross_cents"])
        claw = int(r["clawback_cents"])
        net = max(0, gross - claw)
        bps = int(r["commission_bps"])
        est_comm = (net * bps) // 10000
        out.append(
            {
                "partner_id": r["partner_id"],
                "name": r["name"],
                "promo_code": r["promo_code"] or "",
                "commission_pct": round(bps / 100.0, 2),
                "payout_rail": r["payout_rail"],
                "gross_usd": round(gross / 100.0, 2),
                "clawback_usd": round(claw / 100.0, 2),
                "net_usd": round(net / 100.0, 2),
                "est_commission_usd": round(est_comm / 100.0, 2),
                "proposals": int(r["proposals_count"]),
                "proposed_commission_usd": round(int(r["proposed_commission_cents"]) / 100.0, 2),
            }
        )
    return out


def main() -> None:
    args = sys.argv[1:]
    data = get_report()

    if "--json" in args:
        print(json.dumps(data, indent=2))
        return

    if "--csv" in args:
        idx = args.index("--csv")
        out_path = args[idx + 1] if idx + 1 < len(args) else "partner_report.csv"
        fieldnames = list(data[0].keys()) if data else [
            "partner_id", "name", "promo_code", "commission_pct", "payout_rail",
            "gross_usd", "clawback_usd", "net_usd", "est_commission_usd",
            "proposals", "proposed_commission_usd",
        ]
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        print(f"Wrote {len(data)} partner rows to {out_path}")
        return

    if not data:
        print("No partners registered yet.")
        return

    for row in data:
        print(
            f"{row['partner_id']} | {row['name']} | code={row['promo_code']} | "
            f"rate={row['commission_pct']}% | rail={row['payout_rail']} | "
            f"net=${row['net_usd']:.2f} | est_comm=${row['est_commission_usd']:.2f} | "
            f"proposals={row['proposals']} (${row['proposed_commission_usd']:.2f})"
        )


if __name__ == "__main__":
    main()
