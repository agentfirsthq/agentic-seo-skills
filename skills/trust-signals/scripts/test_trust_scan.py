import unittest

import trust_scan


def page(url, text, links=(), jsonld=()):
    return {"status": 200, "final_url": url, "text": text, "links": [{"url": u, "text": "", "rel": ""} for u in links],
            "jsonld": [{"valid_json": True, "types": [], "data": d} for d in jsonld]}


ARTICLE = page(
    "https://x.com/blog/a", "Standing desks tested. By Jane Roe. Updated March 3, 2026. Body text.",
    ["https://x.com/about", "https://x.com/contact/", "https://x.com/editorial-policy", "https://other.org/study", "https://twitter.com/x"],
    [{"@type": "BlogPosting", "author": {"@type": "Person", "name": "Jane Roe"}, "datePublished": "2026-01-02"}],
)
BARE = page("https://x.com/blog/b", "A post with nothing else.", ["https://x.com/privacy"], [{"@type": "Article"}])


class TrustScanTest(unittest.TestCase):
    def test_signals(self):
        s = trust_scan.signals(ARTICLE)
        self.assertTrue(s["is_article"])
        self.assertEqual(s["author_in_jsonld"], "Jane Roe")
        self.assertEqual(s["byline_in_text"], "By Jane Roe")
        self.assertEqual(s["external_links"], 1)
        self.assertEqual(s["date_published_jsonld"], "2026-01-02")
        self.assertTrue(s["date_in_text"].startswith("Updated March 3, 2026"))

    def test_bare_article_has_nothing(self):
        s = trust_scan.signals(BARE)
        self.assertTrue(s["is_article"])
        self.assertIsNone(s["author_in_jsonld"])
        self.assertIsNone(s["byline_in_text"])
        self.assertIsNone(s["date_in_text"])
        self.assertEqual(s["external_links"], 0)

    def test_site_links(self):
        found = trust_scan.site_links([ARTICLE, BARE])
        self.assertEqual(found["about"], ["https://x.com/about"])
        self.assertEqual(found["editorial_policy"], ["https://x.com/editorial-policy"])
        self.assertEqual(found["privacy"], ["https://x.com/privacy"])
        self.assertEqual(found["terms"], [])


if __name__ == "__main__":
    unittest.main()
