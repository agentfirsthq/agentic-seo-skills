import unittest

import lint_text

PHRASES = lint_text.load_phrases(lint_text.DEFAULT_PHRASES)

DRAFT = """# Standing desk height

A standing desk should put your elbows at 90 degrees. Measure from the floor to your bent elbow.

## How high should a standing desk be?

In today's fast-paced world, 73% of people leverage desks. Prices start at $299.

Prices start at $299 per the [maker's page](https://example.com/price).

## Pricing
Delve into it [VERIFY: motor warranty].
"""


class LintTest(unittest.TestCase):
    def setUp(self):
        self.out = lint_text.lint(DRAFT, PHRASES)

    def test_banned_phrases_found_with_line(self):
        found = {(b["phrase"], b["line"]) for b in self.out["banned_phrases"]}
        self.assertIn(("in today's fast-paced world", 7), found)
        self.assertIn(("leverage", 7), found)
        self.assertIn(("delve", 12), found)

    def test_sourced_paragraph_is_not_flagged(self):
        unsourced = [c for c in self.out["claims_to_verify"] if not c["sourced_in_paragraph"]]
        self.assertTrue(all(c["line"] == 7 for c in unsourced))
        self.assertEqual(self.out["unsourced_claims"], 2)

    def test_structure_counts(self):
        self.assertEqual(self.out["first_paragraph_words"], 18)
        self.assertEqual((self.out["h2_count"], self.out["h2_as_questions"]), (2, 1))
        self.assertEqual(len(self.out["open_placeholders"]), 1)

    def test_clean_word_not_matched_inside_longer_word(self):
        out = lint_text.lint("Seamlessly is banned but leveraged is a different word.", PHRASES)
        self.assertEqual([b["phrase"] for b in out["banned_phrases"]], ["seamlessly"])


if __name__ == "__main__":
    unittest.main()
