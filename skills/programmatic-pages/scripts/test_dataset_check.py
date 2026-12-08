import unittest

import dataset_check as dc


def rows():
    base = [
        {"slug": "austin", "name": "Austin", "state": "TX", "avg_rent": "1650", "top_area": "Zilker", "note": "Tech hub", "blurb": "Standard text"},
        {"slug": "dallas", "name": "Dallas", "state": "TX", "avg_rent": "1500", "top_area": "Uptown", "note": "Finance", "blurb": "Standard text"},
        {"slug": "tiny", "name": "Tiny", "state": "TX", "avg_rent": "", "top_area": "n/a", "note": "", "blurb": "Standard text"},
        {"slug": "dallas", "name": "Dallas 2", "state": "TX", "avg_rent": "1", "top_area": "x", "note": "y", "blurb": "Standard text"},
        {"slug": "twin-a", "name": "Twin", "state": "OK", "avg_rent": "900", "top_area": "Center", "note": "Quiet", "blurb": "Standard text"},
        {"slug": "twin-b", "name": "Twin", "state": "OK", "avg_rent": "900", "top_area": "Center", "note": "Quiet", "blurb": "Standard text"},
        {"slug": "", "name": "No slug", "state": "TX", "avg_rent": "5", "top_area": "a", "note": "b", "blurb": "Standard text"},
    ]
    return base


class DatasetTest(unittest.TestCase):
    def setUp(self):
        self.stats, v = dc.analyze(rows(), "slug", ["name", "avg_rent"], min_fields=4, min_unique_fields=3, min_unique_share=0.2)
        self.v = {x["key"] or "(empty)": x for x in v}

    def test_shared_field_adds_no_unique_value(self):
        self.assertFalse(self.stats["blurb"]["adds_unique_value"])
        self.assertTrue(self.stats["top_area"]["adds_unique_value"])

    def test_verdicts(self):
        self.assertEqual(self.v["austin"]["verdict"], "index")
        self.assertEqual(self.v["dallas"]["verdict"], "skip")
        self.assertIn("missing required", self.v["tiny"]["reason"])
        self.assertEqual(self.v["(empty)"]["verdict"], "skip")
        self.assertEqual(self.v["twin-a"]["verdict"], "noindex")
        self.assertIn("identical", self.v["twin-b"]["reason"])

    def test_sample_is_deterministic_and_excludes_skipped(self):
        _, verdicts = dc.analyze(rows(), "slug", ["name", "avg_rent"], 4, 3, 0.2)
        a = dc.pick_sample(verdicts, 3, 1)
        self.assertEqual(a, dc.pick_sample(verdicts, 3, 1))
        self.assertTrue(all(v["verdict"] != "skip" for v in a))


if __name__ == "__main__":
    unittest.main()
