import unittest

import refresh_scan

TEXT = "Best CRM tools in 2022. Plans cost $29/month in 2023 and $49 per seat. Version 2.4.1 is the latest. Founded in 2026."


class RefreshScanTest(unittest.TestCase):
    def test_signals(self):
        out = refresh_scan.scan_text(TEXT, 2026)
        self.assertEqual([y["year"] for y in out["years"]], [2022, 2023])
        self.assertEqual([y["age"] for y in out["years"]], [4, 3])
        self.assertEqual(out["prices"][0]["text"], "$29/month")
        self.assertEqual(out["versions"][0]["text"], "Version 2.4.1")
        self.assertEqual(out["relative_time"][0]["text"], "latest")

    def test_serp_gaps(self):
        def sp(*heads):
            return {"headings": [{"level": "h2", "text": h} for h in heads]}
        serp = [sp("Pricing plans", "Integrations"), sp("Pricing plans compared", "Security"), sp("Integrations list", "Pricing")]
        own = [{"level": "h2", "text": "Integrations"}]
        out = refresh_scan.serp_gaps(own, "We cover integrations and pricing plans in detail.", serp)
        topics = {g["topic"]: g for g in out["topics_not_in_page_headings"]}
        self.assertEqual(list(topics), ["Pricing plans"])
        self.assertTrue(topics["Pricing plans"]["mentioned_in_page_text"])


if __name__ == "__main__":
    unittest.main()
