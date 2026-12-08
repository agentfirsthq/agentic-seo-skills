import unittest

import serp_terms


def page(url, heads, text, wc=500):
    return {"url": url, "headings": [{"level": "h2", "text": h} for h in heads], "text": text, "word_count": wc,
            "empty_shell_suspect": False}


class SerpTermsTest(unittest.TestCase):
    def setUp(self):
        self.pages = [
            page("a", ["What is a standing desk?", "Best standing desks", "Pricing"], "A standing desk raises. Is it worth it? Standing desk height matters."),
            page("b", ["What is a standing desk", "Standing desk height", "Our team"], "Standing desk height matters. Standing desk motor."),
            page("c", ["Best standing desk for home", "Standing desk height"], "Pick a standing desk by height. Standing desk motor."),
        ]

    def test_common_headings_need_votes(self):
        out = serp_terms.summarize(self.pages)
        heads = {h["heading"]: h["pages"] for h in out["common_headings"]}
        self.assertEqual(out["votes_needed_for_common"], 2)
        self.assertEqual(sum(1 for v in heads.values() if v == 3), 1)
        self.assertTrue(any("height" in h.lower() for h in heads))
        singles = [s["heading"] for s in out["single_page_headings"]]
        self.assertIn("Pricing", singles)
        self.assertIn("Our team", singles)

    def test_terms_and_questions(self):
        out = serp_terms.summarize(self.pages)
        terms = {t["term"]: t["pages"] for t in out["common_terms"]}
        self.assertEqual(terms["standing desk"], 3)
        self.assertTrue(any(q["question"].startswith("what is a standing desk") for q in out["questions"]))

    def test_word_counts_are_context(self):
        self.assertEqual(serp_terms.summarize(self.pages)["word_count_context_only"]["median"], 500)


if __name__ == "__main__":
    unittest.main()
