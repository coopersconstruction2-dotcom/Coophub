import json
import subprocess
#!/usr/bin/env python3
"""Unit tests for Coop ledger guardrails, ingestion, and reconciliation."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

import ingest_payout

ROOT = Path(__file__).resolve().parent
MIGRATION = ROOT / "migrations" / "001_coop_ledger.sql"


class CoopLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_coop.sqlite3"
        self.conn = sqlite3.connect(self.db_path)
        self.conn.executescript(MIGRATION.read_text(encoding="utf-8"))
        self.conn.execute(
            "INSERT INTO tenants (tenant_id, owner_name) VALUES ('coop_primary', 'Steven Cooper')"
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_insert_trigger_blocks_missing_settlement_ref(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                """
                INSERT INTO ledger_entries (
                  tenant_id, invoice_id, rail, settlement_ref,
                  gross_amount, fee_amount, net_amount, status
                ) VALUES ('coop_primary', 'INV-1', 'cash_app', '', 100.0, 0.0, 100.0, 'verified_settled')
                """
            )

    def test_ingest_is_idempotent_on_settlement_ref(self) -> None:
        rec = {
            "tenant_id": "coop_primary",
            "invoice_id": "INV-2",
            "rail": "cash_app",
            "settlement_ref": "REF-1",
            "gross_amount": 100.0,
            "fee_amount": 2.5,
            "status": "verified_settled",
        }
        first = ingest_payout.ingest_record(self.conn, rec)
        second = ingest_payout.ingest_record(self.conn, rec)
        self.conn.commit()

        self.assertTrue(first.startswith("inserted:"))
        self.assertTrue(second.startswith("updated:"))

        count, net = self.conn.execute(
            "SELECT COUNT(*), SUM(net_amount) FROM ledger_entries"
        ).fetchone()
        self.assertEqual(count, 1)
        self.assertAlmostEqual(net, 97.5)


    def test_update_trigger_blocks_missing_settlement_ref(self) -> None:
        self.conn.execute(
            """
            INSERT INTO ledger_entries (
              tenant_id, invoice_id, rail, settlement_ref,
              gross_amount, fee_amount, net_amount, status
            ) VALUES ('coop_primary', 'INV-3', 'cash_app', NULL, 50.0, 0.0, 50.0, 'pending')
            """
        )
        self.conn.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "UPDATE ledger_entries SET status = 'verified_settled' WHERE invoice_id = 'INV-3'"
            )

    def test_reconcile_and_receipt_cli_smoke(self) -> None:
        for script in ("reconcile.py", "receipt.py"):
            proc = subprocess.run(
                ["python3", script, "--help"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertIn(proc.returncode, (0, 2), msg=f"{script} failed: {proc.stderr}")



    def test_tenant_configs_have_required_fields(self) -> None:
        tenant_files = sorted(Path("tenants").glob("*.json"))
        self.assertGreaterEqual(len(tenant_files), 2)
        for cfg_path in tenant_files:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(data.get("tenant_id"), cfg_path.stem)
            self.assertTrue(data.get("owner_name"))
            self.assertIn("buffer_pct", data.get("float_rules", {}))
            self.assertTrue(data.get("verification", {}).get("allowed_rails"))



if __name__ == "__main__":
    unittest.main()
