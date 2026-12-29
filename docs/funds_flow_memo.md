# Coop Funds-Flow & Reconciliation Memo

| Stage | Where It Happens | What Moves / Is Stored | Control / Proof Required |
| :--- | :--- | :--- | :--- |
| 1. Intake & Billing | Client invoices, marketplaces, portals, or coop apps | Expected payout amounts, job/task IDs, fees, splits | Invoice/contract reference; no funds held in app |
| 2. Staging Queue | coop.sqlite3 (payout_queue) | status = 'ready' or 'awaiting_rail', idempotency_key | Local audit log (payout_audit_log); not a cash balance |
| 3. Settlement Rail | Licensed Bank / Credit Union / Sponsor Rail | Real ACH, wire, eCheck, or approved card/P2P transfer | Bank routing/account or partner FBO/settlement rail |
| 4. Reconciliation | Controller (coop_payout_controller.py) | Match external trace/statement ID to staged row | cashout_ref required before flipping to settled |
| 5. Exceptions & Disputes | Bank/CU Ops + Coop Support | Chargebacks, returns, reversals, unverified items | Quarantined as unverified_cashed_out or test_entry |

```text
[Client / Platform / Opportunity]
        |
        v  (Invoice / Payout Signal)
[Coop Staging Ledger: awaiting_rail / ready]
        |
        v  (Real ACH / Wire / Partner Rail)
[Licensed Bank or Credit Union Account]
        |
        v  (Statement / Trace ID -> cashout_ref)
[Reconciled Ledger: settled]   |   [Returns/Disputes -> quarantined]
cd ~/coop && mkdir -p docs

cat <<'EOF' > docs/branch_brief.md
# DFW Bank & Credit Union Branch Visit Brief — Coops Banking

1. Immediate need: Business checking/treasury account with ACH and wire receiving so bank-required clients can settle directly.
2. Medium-term goal: Intro to commercial treasury, BaaS, or partner-bank/credit-union teams to evaluate a co-branded program while keeping affiliate/CUSO separation intact.
3. Ledger rule: coop.sqlite3 (payout_queue and coop_payout_controller.py) is strictly staging and reconciliation; no customer funds are held in local DBs, and no FDIC/NCUA claims are made without partner approval.
