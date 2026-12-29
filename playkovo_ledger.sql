PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL DEFAULT 'playkovo',
    game_title TEXT NOT NULL,
    build_version TEXT NOT NULL,
    zip_sha256 TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft'
);

CREATE TABLE IF NOT EXISTS payout_statements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER REFERENCES submissions(id),
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL,
    reported_amount_usd REAL NOT NULL DEFAULT 0.0,
    currency TEXT NOT NULL DEFAULT 'USD',
    source_type TEXT NOT NULL DEFAULT 'reported',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS settlements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    statement_id INTEGER REFERENCES payout_statements(id),
    settled_amount_usd REAL NOT NULL,
    payout_rail TEXT NOT NULL,
    tx_reference TEXT NOT NULL UNIQUE,
    settled_at TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'settled'
);
