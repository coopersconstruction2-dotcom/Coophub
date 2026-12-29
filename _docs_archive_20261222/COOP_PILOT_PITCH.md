# Coop — Pilot & Licensing Brief

- **Generated (UTC):** 2026-12-20T04:34:50Z
- **Deployment:** `Coop` on `netlify` (`https://coop-public-deploy.netlify.app`)
- **Manifest SHA-256 Prefix:** `2c0616c3366e329b`

## Verified Control-Plane State
- Local-first [Python](https://www.python.org/) + [SQLite](https://www.sqlite.org/) launch registry with idempotent hourly outbox queueing.
- Automated [cronie](https://github.com/cronie-crond/cronie) hourly runner (`tower_hourly_tick.sh`) guarded by `.hourly_coop.lock`.
- Explicit credential gating on `social_and_community_feeds` (`gated_no_creds`) and SHA-256 payload receipts across all 48 outbox rows.

## Releases & Rollback References
- `rel-1797740341-2c0616c3` (`verified_live`) -> ref: `48f17f6`

## Outbox Receipt Summary
- `android_termux_and_apk`: 12 `dry_run_ok` (`dry_run_verified`, 12/12 hashed)
- `ios_web_app`: 12 `dry_run_ok` (`dry_run_verified`, 12/12 hashed)
- `social_and_community_feeds`: 12 `dry_run_ok` (`gated_no_creds`, 12/12 hashed)
- `web_pwa`: 12 `dry_run_ok` (`dry_run_verified`, 12/12 hashed)

## Revenue & Payout Disclosure (No Simulated Figures)
- **Payout Queue Status Counts:** `[["cancelled", 2]]`
- **Verified Settled Revenue:** `$0.00` recorded in current snapshot (test, cancelled, and unverified entries are excluded from revenue claims).
- **Commercial Positioning:** Paid pilot, custom integration, or revenue-share rollout backed by real processor webhooks/receipts.
