import sqlite3
import tempfile
import unittest
from pathlib import Path

from coop_demand_discovery import DiscoveryCollector, DiscoveryRecord


class DiscoveryCollectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_coop.sqlite3"
        self.conn = sqlite3.connect(self.db_path)
        self.collector = DiscoveryCollector(self.conn)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_tracking_params_and_www_deduplicate(self) -> None:
        r1 = DiscoveryRecord(
            title="Public Grant Portal",
            source_url="https://www.example.org/grants/2026/",
            source_category="software_business_services",
            country="United States",
            city="Dallas",
            business_lane="office",
            evidence="Listed on public portal",
        )
        r2 = DiscoveryRecord(
            title="Public Grant Portal",
            source_url="https://example.org/grants/2026?utm_source=feed",
            source_category="software_business_services",
            country="United States",
            city="Dallas",
            business_lane="office",
            evidence="Same public portal with tracking query",
        )
        id1, inserted1 = self.collector.intake(r1)
        id2, inserted2 = self.collector.intake(r2)
        self.assertEqual(id1, id2)
        self.assertTrue(inserted1)
        self.assertFalse(inserted2)

    def test_different_cities_stay_distinct(self) -> None:
        r_dallas = DiscoveryRecord(
            title="Studio RFP",
            source_url="https://example.org/rfp",
            source_category="studio",
            country="United States",
            city="Dallas",
            business_lane="studio",
            evidence="Public RFP notice",
        )
        r_london = DiscoveryRecord(
            title="Studio RFP",
            source_url="https://example.org/rfp",
            source_category="studio",
            country="United Kingdom",
            city="London",
            business_lane="studio",
            evidence="Public RFP notice",
        )
        _, ins1 = self.collector.intake(r_dallas)
        _, ins2 = self.collector.intake(r_london)
        self.assertTrue(ins1)
        self.assertTrue(ins2)

    def test_verification_status_updates_and_appends_note(self) -> None:
        rec = DiscoveryRecord(
            title="Connectivity Program",
            source_url="https://example.org/wifi",
            source_category="internet_connectivity",
            country="Canada",
            city="Toronto",
            business_lane="service",
            evidence="Initial public listing",
        )
        rec_id, _ = self.collector.intake(rec)
        self.collector.set_verification_status(
            rec_id, "verified_public", "Confirmed via public RSS feed"
        )
        row = self.conn.execute(
            "SELECT verification_status, evidence FROM worldwide_discoveries WHERE record_id = ?",
            (rec_id,),
        ).fetchone()
        self.assertEqual(row[0], "verified_public")
        self.assertIn("[verify] Confirmed via public RSS feed", row[1])


if __name__ == "__main__":
    unittest.main()


class DiscoveryQueryAndBridgeTests(unittest.TestCase):
    def setUp(self) -> None:
        from coop_demand_discovery import (
            list_discoveries,
            promote_verified_to_candidate,
            summary_counts,
        )
        self.list_discoveries = list_discoveries
        self.promote_verified_to_candidate = promote_verified_to_candidate
        self.summary_counts = summary_counts
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = sqlite3.connect(Path(self.tmp.name) / "test_bridge.sqlite3")
        self.collector = DiscoveryCollector(self.conn)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_filter_and_summary_counts(self) -> None:
        self.collector.intake_batch([
            DiscoveryRecord(
                title="Dallas Kitchen RFP",
                source_url="https://example.org/kitchen-rfp",
                source_category="discounts",
                country="United States",
                city="Dallas",
                business_lane="kitchen",
                evidence="Public municipal catering portal",
                verification_status="verified_public",
            ),
            DiscoveryRecord(
                title="Tokyo Game Jam Sponsor Call",
                source_url="https://example.jp/game-jam",
                source_category="gaming",
                country="Japan",
                city="Tokyo",
                business_lane="platform",
                evidence="Public event page",
            ),
        ])
        dallas_kitchen = self.list_discoveries(
            self.conn, business_lane="kitchen", city="Dallas"
        )
        self.assertEqual(len(dallas_kitchen), 1)
        self.assertEqual(dallas_kitchen[0]["title"], "Dallas Kitchen RFP")

        counts = self.summary_counts(self.conn)
        self.assertEqual(counts["by_lane"]["kitchen"], 1)
        self.assertEqual(counts["by_lane"]["platform"], 1)
        self.assertEqual(counts["by_status"]["verified_public"], 1)
        self.assertEqual(counts["by_status"]["unverified"], 1)

    def test_promote_verified_to_candidate_is_fail_closed(self) -> None:
        rec = DiscoveryRecord(
            title="Public Office Automation Tender",
            source_url="https://example.org/tender-42",
            source_category="software_business_services",
            country="United States",
            city="Dallas",
            business_lane="office",
            evidence="Open procurement RSS",
        )
        rec_id, _ = self.collector.intake(rec)

        with self.assertRaises(ValueError):
            self.promote_verified_to_candidate(self.conn, rec_id)

        self.collector.set_verification_status(
            rec_id, "verified_public", "Verified HTTPS public tender"
        )
        candidate = self.promote_verified_to_candidate(
            self.conn, rec_id, contact_route="https://example.org/tender-42/contact"
        )
        self.assertEqual(candidate["status"], "candidate")
        self.assertEqual(candidate["already_contacted"], 0)
        self.assertEqual(candidate["paid_buyer_confirmed"], 0)
        self.assertEqual(candidate["business_match"], "office")
