import csv
import sqlite3
import sys


def approve(proposal_id: str, db_path: str = "coop.sqlite3") -> None:
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        """SELECT proposal_id, partner_id, period_label, gross_cents, clawback_cents, commission_cents, status
           FROM partner_payout_proposals WHERE proposal_id = ?""",
        (proposal_id,),
    ).fetchone()
    if not row:
        raise SystemExit(f"Not found: {proposal_id}")
    pid, partner_id, period, gross, claw, comm, status = row
    net = max(0, int(gross) - int(claw))
    if net <= 0 or int(comm) <= 0:
        with conn:
            conn.execute(
                "UPDATE partner_payout_proposals SET status = 'held_clawback' WHERE proposal_id = ?",
                (pid,),
            )
        print(f"HELD {pid} ({partner_id}, {period}): net=${net/100:.2f}, commission=${int(comm)/100:.2f}")
        return
    with conn:
        conn.execute(
            "UPDATE partner_payout_proposals SET status = 'approved' WHERE proposal_id = ?",
            (pid,),
        )
    print(f"APPROVED {pid} ({partner_id}, {period}): pay ${int(comm)/100:.2f} manually after verifying rail.")


def export_approved_csv(out_path: str = "approved_payouts.csv", db_path: str = "coop.sqlite3") -> None:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """SELECT pr.proposal_id, pr.partner_id, p.name, p.payout_rail, pr.period_label,
                  pr.gross_cents, pr.clawback_cents, pr.commission_cents, pr.status
           FROM partner_payout_proposals pr
           LEFT JOIN partners p ON p.partner_id = pr.partner_id
           WHERE pr.status IN ('approved', 'held_clawback', 'proposed')
           ORDER BY pr.created_utc DESC"""
    ).fetchall()
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["proposal_id", "partner_id", "name", "payout_rail", "period_label", "gross_usd", "clawback_usd", "commission_usd", "status"])
        for r in rows:
            w.writerow([
                r["proposal_id"], r["partner_id"], r["name"], r["payout_rail"], r["period_label"],
                f"{int(r['gross_cents'])/100:.2f}", f"{int(r['clawback_cents'])/100:.2f}",
                f"{int(r['commission_cents'])/100:.2f}", r["status"],
            ])
    print(f"Exported {len(rows)} rows -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "approve":
        approve(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "export":
        export_approved_csv(sys.argv[2] if len(sys.argv) > 2 else "approved_payouts.csv")
    else:
        print("Usage:\n  python3 coop_payout_bridge.py approve <proposal_id>\n  python3 coop_payout_bridge.py export [file.csv]")
