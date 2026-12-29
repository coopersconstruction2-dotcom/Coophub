CREATE TABLE IF NOT EXISTS partners (
    partner_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    channel TEXT NOT NULL DEFAULT 'promo_code',
    payout_rail TEXT NOT NULL DEFAULT 'cashapp',
    payout_handle_hint TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS partner_offers (
    offer_id TEXT PRIMARY KEY,
    partner_id TEXT NOT NULL REFERENCES partners(partner_id),
    code TEXT NOT NULL UNIQUE,
    commission_bps INTEGER NOT NULL DEFAULT 1500,
    holdback_days INTEGER NOT NULL DEFAULT 14,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS partner_payout_proposals (
    proposal_id TEXT PRIMARY KEY,
    partner_id TEXT NOT NULL REFERENCES partners(partner_id),
    period_label TEXT NOT NULL,
    gross_cents INTEGER NOT NULL,
    clawback_cents INTEGER NOT NULL DEFAULT 0,
    commission_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed',
    created_utc TEXT NOT NULL
);
