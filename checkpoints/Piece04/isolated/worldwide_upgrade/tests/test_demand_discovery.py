import unittest
from coop_demand_discovery import validate_candidate


class DemandDiscoveryTests(unittest.TestCase):

    def test_valid_candidate(self):
        result = validate_candidate({
            "name": "Example Gaming Community",
            "source_url": "https://example.org/community",
            "country": "United States",
        })
        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["paid_buyer_confirmed"], 0)
        self.assertEqual(result["already_contacted"], 0)

    def test_missing_source_rejected(self):
        with self.assertRaises(ValueError):
            validate_candidate({"name": "Example"})

    def test_http_source_rejected(self):
        with self.assertRaises(ValueError):
            validate_candidate({
                "name": "Example",
                "source_url": "http://example.org",
            })

    def test_invalid_website_rejected(self):
        with self.assertRaises(ValueError):
            validate_candidate({
                "name": "Example",
                "source_url": "https://example.org",
                "website": "http://example.org",
            })

    def test_unknowns_preserved(self):
        result = validate_candidate({
            "name": "Example",
            "source_url": "https://example.org",
            "unknowns": "Contact route not verified",
        })
        self.assertEqual(result["unknowns"], "Contact route not verified")


if __name__ == "__main__":
    unittest.main()
