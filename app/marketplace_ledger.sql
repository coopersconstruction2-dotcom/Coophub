PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS travel_offers (
    offer_id TEXT PRIMARY KEY,
    vertical TEXT NOT NULL CHECK (vertical IN ('hotels', 'flights', 'cruises', 'vacation_rentals', 'experiences')),
    provider_name TEXT NOT NULL,
    provider_ref TEXT NOT NULL,
    market_code TEXT NOT NULL,
    title TEXT NOT NULL,
    destination TEXT NOT NULL,
    list_price_cents INTEGER NOT NULL CHECK (list_price_cents >= 0),
    member_price_cents INTEGER NOT NULL CHECK (member_price_cents >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    commission_bps INTEGER NOT NULL DEFAULT 0,
    cashback_bps INTEGER NOT NULL DEFAULT 0,
    points_rate REAL NOT NULL DEFAULT 0.0,
    is_sponsored INTEGER NOT NULL DEFAULT 0 CHECK (is_sponsored IN (0, 1)),
    availability_status TEXT NOT NULL DEFAULT 'available',
    last_synced_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS travel_bookings (
    booking_id TEXT PRIMARY KEY,
    offer_id TEXT NOT NULL REFERENCES travel_offers(offer_id),
    user_ref TEXT NOT NULL,
    market_code TEXT NOT NULL,
    provider_booking_ref TEXT,
    payment_method TEXT NOT NULL,
    payment_ref TEXT,
    gross_amount_cents INTEGER NOT NULL CHECK (gross_amount_cents >= 0),
    discount_cents INTEGER NOT NULL DEFAULT 0 CHECK (discount_cents >= 0),
    coupon_code TEXT,
    referral_code TEXT,
    booking_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        booking_status IN ('pending', 'confirmed', 'completed', 'cancelled', 'refunded', 'disputed')
    ),
    travel_end_date TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS customer_rewards (
    reward_id TEXT PRIMARY KEY,
    booking_id TEXT REFERENCES travel_bookings(booking_id),
    user_ref TEXT NOT NULL,
    reward_type TEXT NOT NULL CHECK (
        reward_type IN ('cashback', 'loyalty_points', 'referral_reward', 'coupon_discount')
    ),
    amount_cents INTEGER NOT NULL DEFAULT 0,
    points_delta INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'available', 'redeemed', 'voided')
    ),
    settlement_method TEXT,
    verification_ref TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS revenue_ledger (
    ledger_id TEXT PRIMARY KEY,
    booking_id TEXT REFERENCES travel_bookings(booking_id),
    source_channel TEXT NOT NULL,
    revenue_type TEXT NOT NULL CHECK (
        revenue_type IN ('commission', 'referral_fee', 'affiliate', 'advertising')
    ),
    customer_savings_cents INTEGER NOT NULL DEFAULT 0 CHECK (customer_savings_cents >= 0),
    coop_earnings_cents INTEGER NOT NULL DEFAULT 0,
    superbuddy71_share_cents INTEGER NOT NULL DEFAULT 0,
    provider_payout_cents INTEGER NOT NULL DEFAULT 0 CHECK (provider_payout_cents >= 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified', 'pending_settlement', 'verified_settled', 'reversed', 'test_entry')
    ),
    verification_ref TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TRIGGER IF NOT EXISTS trg_revenue_require_ref_on_settle
BEFORE UPDATE OF verification_status ON revenue_ledger
WHEN NEW.verification_status = 'verified_settled'
  AND (NEW.verification_ref IS NULL OR trim(NEW.verification_ref) = '')
BEGIN
    SELECT RAISE(ABORT, 'verification_ref required for verified_settled status');
END;
