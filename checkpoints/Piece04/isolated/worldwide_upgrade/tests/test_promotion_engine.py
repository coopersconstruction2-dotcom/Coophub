import tempfile
import unittest
from pathlib import Path
import coop_promotion_engine as e


class PromotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.sqlite3")
        e.initialize(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def campaign(self):
        return e.campaign_create(self.db, "Test campaign",
                                 "Test objective", ["US"])

    def approved_campaign(self):
        cid = self.campaign()
        e.campaign_approve(self.db, cid, "Owner approved test campaign")
        return cid

    def placement(self):
        return e.placement_add(
            self.db, self.approved_campaign(), "Consenting Test Site",
            "https://example.com/promo", "popup",
            "Site owner consent reference 123", 3)

    def test_campaign_starts_as_draft(self):
        cid = self.campaign()
        with e.connect(self.db) as c:
            self.assertEqual(c.execute(
                "SELECT status FROM coop_campaigns WHERE id=?", (cid,)
            ).fetchone()[0], "draft")

    def test_placement_requires_approved_campaign(self):
        cid = self.campaign()
        with self.assertRaises(ValueError):
            e.placement_add(self.db, cid, "Site", "https://example.com",
                            "popup", "Consent evidence reference", 3)

    def test_placement_requires_https(self):
        cid = self.approved_campaign()
        with self.assertRaises(ValueError):
            e.placement_add(self.db, cid, "Site", "http://example.com",
                            "popup", "Consent evidence reference", 3)

    def test_event_requires_approved_placement(self):
        pid = self.placement()
        with self.assertRaises(ValueError):
            e.record_event(self.db, pid, "impression", "event-1",
                           "Evidence from test system")

    def test_only_verified_events_count(self):
        pid = self.placement()
        e.placement_approve(self.db, pid, "Owner approved test placement")
        eid = e.record_event(self.db, pid, "impression", "event-1",
                             "Test impression evidence")
        self.assertEqual(e.report(self.db)["verified_totals"]["impression"], 0)
        e.verify_event(self.db, eid, "Independent test verification")
        self.assertEqual(e.report(self.db)["verified_totals"]["impression"], 1)

    def test_duplicate_event_key_rejected(self):
        pid = self.placement()
        e.placement_approve(self.db, pid, "Owner approved test placement")
        e.record_event(self.db, pid, "click", "same-key",
                       "First event evidence")
        with self.assertRaises(Exception):
            e.record_event(self.db, pid, "click", "same-key",
                           "Duplicate event evidence")


if __name__ == "__main__":
    unittest.main()
