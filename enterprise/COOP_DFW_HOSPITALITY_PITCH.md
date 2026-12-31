# Coop All-in-One Hub — Hospitality & Multi-Lane Operations Pitch

**Operator:** Steven Cooper | **Base:** Dallas, TX (CST/CDT)

## Built for Real Operators
- **Client Intake & Booking (`star`):** Mobile-first PWA entry for reservations, slots, and deposits.
- **Ops & Queue Control (`moon`):** Internal lane tracking across `studio`, `kitchen`, `office`, and `service`.
- **Audit-First Settlement:** Requires a transaction reference ID before marking any payout `verified_cashed_out`, and keeps `test_entry` rows out of revenue totals.

## Packages (Ownership Retained)
- **Pilot / Single Lane:** $500 setup + $150/mo
- **Multi-Lane Operator:** $1,500 setup + $499/mo
- **Enterprise / White-Label (Custom Domain + Android TWA):** $5,000 setup + $1,999/mo

## 15-Minute Pilot Close
1. Share live HTTPS hub URL ([Cloudflare Pages](https://pages.cloudflare.com/) or [GitHub Pages](https://pages.github.com/)).
2. Map the client's first lane in `shared/lanes.json`.
3. Collect setup deposit via [Stripe](https://stripe.com/), [PayPal](https://www.paypal.com/), [Cash App](https://cash.app/), or eCheck and log `tx_reference` in `enterprise/payout_reconciliation_template.csv`.
