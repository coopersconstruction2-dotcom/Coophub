import sqlite3
import sys


def approve_proposal(proposal_id: str, db_path: str = "coop.sqlite3") -> None:
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT proposal_id, partner_id, gross_cents, clawback_cents, commission_cents, status FROM partner_payout_proposals WHERE proposal_id = ?",
        (proposal_id,),
    ).fetchone()
    if not row:
        raise SystemExit(f"Proposal not found: {proposal_id}")
    pid, partner_id, gross, claw, comm, status = row
    net = max(0, int(gross) - int(claw))
    if net <= 0 or int(comm) <= 0:
        raise SystemExit(f"Refusing to approve {pid}: net_cents={net}, commission_cents={comm}")
    with conn:
        conn.execute(
            "UPDATE partner_payout_proposals SET status = 'approved' WHERE proposal_id = ?",
            (pid,),
        )
    print(f"APPROVED {pid} for {partner_id}: net=${net/100:.2f}, commission=${int(comm)/100:.2f}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 coop_partner_approve.py <proposal_id>")
    approve_proposal(sys.argv[1])
