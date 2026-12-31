# Coop All-in-One Operations Hub — Pitch Sheet

**Operator:** Steven Cooper | **Time Zone:** Central (CST/CDT)

## What It Solves
Consolidates client intake (`star`), internal queue/slot management (`moon`), and audit-ready payout tracking behind one installable PWA and multi-lane hub—avoiding per-seat SaaS bloat and fragmented spreadsheets.

## Commercial Models (Ownership Retained)
- **Pilot / Single Lane:** $500 setup + $150/mo
- **Multi-Lane Operator (Studio, Kitchen, Office, Service):** $1,500 setup + $499/mo
- **Enterprise / White-Label (Custom Domain + Android TWA):** $5,000 setup + $1,999/mo

## Settlement & Controls
- Every `cashed_out` ledger entry requires a transaction reference ID.
- `test_entry` and `unverified_cashed_out` rows are excluded from live revenue totals.
- Supports [Stripe](https://stripe.com/), [PayPal](https://www.paypal.com/), [Cash App](https://cash.app/), and eCheck settlements.

## Next Step (15-Minute Pilot)
1. Deploy hub to HTTPS ([Cloudflare Pages](https://pages.cloudflare.com/) or [GitHub Pages](https://pages.github.com/)).
2. Map client's first lane in `tenants_blueprint.json`.
3. Collect deposit via invoice/payment link with reference logging.
