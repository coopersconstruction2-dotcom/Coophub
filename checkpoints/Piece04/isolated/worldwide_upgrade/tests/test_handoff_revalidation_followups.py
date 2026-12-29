"""Additional offline-only checks for changes after native approval."""
import sys
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import test_cross_boundary_regressions as base

class FollowupRevalidationTests(unittest.TestCase):
    setUp = base.CrossBoundaryRegressionTests.setUp
    tearDown = base.CrossBoundaryRegressionTests.tearDown
    request = base.CrossBoundaryRegressionTests.request
    approve = base.CrossBoundaryRegressionTests.approve
    def test_revoked_binding_after_approval_blocks_handoff(self):
        r = self.request(); self.approve(r)
        with self.core.connect() as c:
            c.execute('UPDATE coop_work_bindings SET revoked=1 WHERE id=3')
        called = []
        with self.assertRaises(base.mod.HandoffError):
            base.mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver, handoff=lambda u: called.append(u) or True)
        self.assertEqual(called, [])

    def test_task_state_change_after_approval_blocks_handoff(self):
        r = self.request(); self.approve(r)
        with self.core.connect() as c:
            c.execute("UPDATE assigned_tasks SET status='completed' WHERE id=11")
        called = []
        with self.assertRaises(base.mod.HandoffError):
            base.mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver, handoff=lambda u: called.append(u) or True)
        self.assertEqual(called, [])

    def test_allowlist_change_after_approval_blocks_handoff(self):
        r = self.request(); self.approve(r)
        class DenyAll:
            def validate_url(self, url): raise ValueError('policy changed')
        called = []
        with self.assertRaises(base.mod.HandoffError):
            base.mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=DenyAll(), handoff=lambda u: called.append(u) or True)
        self.assertEqual(called, [])

    def test_boolean_lead_id_is_rejected(self):
        with self.assertRaises(base.mod.HandoffError):
            base.mod.request_for_binding(3, True, core=self.core, worker=self.worker, driver=self.driver)
        with self.worker.connect() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM approvals').fetchone()[0], 0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
