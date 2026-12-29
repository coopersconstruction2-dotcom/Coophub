PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS social_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    account_name TEXT,
    external_account_id TEXT,
    connection_status TEXT NOT NULL DEFAULT 'NOT_CONNECTED',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS publishing_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    account_id INTEGER,
    content_text TEXT,
    media_path TEXT,
    scheduled_at TEXT,
    status TEXT NOT NULL DEFAULT 'DRAFT',
    created_at TEXT NOT NULL,
    FOREIGN KEY(account_id) REFERENCES social_accounts(id)
);

CREATE TABLE IF NOT EXISTS approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    decision TEXT NOT NULL,
    approved_at TEXT,
    FOREIGN KEY(job_id) REFERENCES publishing_jobs(id)
);

CREATE TABLE IF NOT EXISTS publishing_receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    external_post_id TEXT,
    post_url TEXT,
    result TEXT NOT NULL,
    verified_at TEXT,
    FOREIGN KEY(job_id) REFERENCES publishing_jobs(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL
);
