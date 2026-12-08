import unittest

import kwlist


class KwlistTest(unittest.TestCase):
    def test_merge_word_order_and_sources(self):
        rows = [
            {"keyword": "Running Shoes Women", "source": "autocomplete"},
            {"keyword": "women running shoes", "source": "paa", "volume": "1,300", "volume_source": "dataforseo 2026-12-08"},
        ]
        out, dropped = kwlist.build(rows, [])
        self.assertEqual(len(out), 1)
        self.assertEqual(dropped, 1)
        self.assertEqual(out[0]["source"], "autocomplete|paa")
        self.assertEqual(out[0]["volume"], 1300)

    def test_volume_never_invented(self):
        out, _ = kwlist.build([{"keyword": "trail shoes", "source": "serp", "volume": "n/a"}], [])
        self.assertEqual(out[0]["volume"], "")
        self.assertEqual(out[0]["volume_source"], "")

    def test_intent_patterns(self):
        cases = {
            "buy trail shoes": "transactional",
            "best trail shoes": "commercial",
            "how to lace trail shoes": "informational",
            "acme trail shoes": "navigational",
            "trail shoes": "unclassified",
        }
        for keyword, expected in cases.items():
            self.assertEqual(kwlist.classify(keyword, ["acme"]), expected, keyword)

    def test_given_intent_kept(self):
        out, _ = kwlist.build([{"keyword": "trail shoes", "source": "serp", "intent": "Commercial"}], [])
        self.assertEqual((out[0]["intent"], out[0]["intent_basis"]), ("commercial", "given"))


if __name__ == "__main__":
    unittest.main()
