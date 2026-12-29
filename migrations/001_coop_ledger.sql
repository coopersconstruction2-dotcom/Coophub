BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS tenants (
  tenant_id TEXT PRIMARY KEY,
  owner_name TEXT NOT NULL DEFAULT 'Steven Cooper',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  status TEXT NOT NULL DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS ledger_entries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL REFERENCES tenants(tenant_id),
  invoice_id TEXT,
  rail TEXT NOT NULL,                  -- stripe, cash_app, paypal, echeck, affiliate, eval_panel
  settlement_ref TEXT,               -- required before marking verified_settled
  gross_amount REAL NOT NULL DEFAULT 0.0,
  fee_amount REAL NOT NULL DEFAULT 0.0,
  net_amount REAL NOT NULL DEFAULT 0.0,
  status TEXT NOT NULL DEFAULT 'pending', -- pending, verified_settled, unverified_cashed_out, test_entry, refunded, disputed
  verified_at TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_ledger_tenant_status ON ledger_entries(tenant_id, status);
CREATE INDEX IF NOT EXISTS idx_ledger_settlement_ref ON ledger_entries(settlement_ref);

CREATE TRIGGER IF NOT EXISTS trg_require_settlement_ref
BEFORE UPDATE OF status ON ledger_entries
WHEN NEW.status = 'verified_settled'
  AND (NEW.settlement_ref IS NULL OR trim(NEW.settlement_ref) = '')
BEGIN
  SELECT RAISE(ABORT, 'settlement_ref is required to mark verified_settled');
END;

CREATE TRIGGER IF NOT EXISTS trg_require_settlement_ref_insert
BEFORE INSERT ON ledger_entries
WHEN NEW.status = 'verified_settled'
  AND (NEW.settlement_ref IS NULL OR trim(NEW.settlement_ref) = '')
BEGIN
  SELECT RAISE(ABORT, 'settlement_ref is required to insert verified_settled');
END;

COMMIT;
