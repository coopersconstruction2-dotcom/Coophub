import unittest
from coop_demand_discovery import (
    SOURCE_REGISTRY,
    list_demand_sources,
)


class DemandSourceRegistryTests(unittest.TestCase):

    def test_all_six_categories_exist(self):
        categories = {item["category"] for item in SOURCE_REGISTRY}
        self.assertEqual(len(categories), 6)

    def test_each_category_has_channels_and_queries(self):
        for item in SOURCE_REGISTRY:
            self.assertTrue(item["channels"])
            self.assertTrue(item["queries"])

    def test_category_filter(self):
        results = list_demand_sources("gaming")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["category"], "gaming")

    def test_unknown_category_rejected(self):
        with self.assertRaises(ValueError):
            list_demand_sources("unknown")

    def test_empty_registry_not_returned(self):
        self.assertEqual(len(list_demand_sources()), 6)


if __name__ == "__main__":
    unittest.main()
