# Coops Banking — Partner Intake Sheet

- Entity / Brand: Coop (Dallas / DFW, Central Time)
- Primary Contact: Steven Cooper
- Requested Track: [x] Commercial Checking/Treasury  [ ] Sponsor Bank / BaaS  [ ] Credit Union / CUSO Pilot
- Target Rails: ACH receive/originate, wire receive, card issuing (future), reconciliation webhooks
- Estimated Monthly Volume: $5,000
- Average Ticket / Payout Size: $250
- Expected Chargeback / Return Rate: <1%
- Compliance & Governance:
  - Beneficial Ownership (BOI) & EIN docs: Ready
  - BSA / AML / OFAC / KYC owner: TBD (external counsel/advisor)
  - Affiliate & CUSO separation memo: docs/funds_flow_memo.md
  - Staging-only software boundary: coop.sqlite3 / payout_queue (no custody, external cashout_ref required)
