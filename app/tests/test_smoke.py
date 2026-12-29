import sqlite3
import tempfile
import unittest
from pathlib import Path


class CoopSmokeTests(unittest.TestCase):
    def test_sqlite_temp_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "smoke.sqlite3"
            with sqlite3.connect(db_path) as conn:
                conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
                conn.execute("INSERT INTO t (val) VALUES ('ok')")
                integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
                count = conn.execute("SELECT COUNT(*) FROM t").fetchone()[0]
            self.assertEqual(integrity, "ok")
            self.assertEqual(count, 1)

    def test_core_scripts_compile(self):
        root = Path(__file__).resolve().parents[2]
        for rel in ("app/coop_control.py", "app/coop_payout_bridge.py"):
            target = root / rel
            self.assertTrue(target.is_file(), f"Required file missing: {target}")
            compile(target.read_bytes(), str(target), "exec")


if __name__ == "__main__":
    unittest.main()
