import datetime
import unittest

import facts_check

TODAY = datetime.date(2026, 12, 8)


def row(product, attribute, value, url, fetched):
    return {"product": product, "attribute": attribute, "value": value, "source_url": url, "fetched": fetched}


class FactsTest(unittest.TestCase):
    def test_flags(self):
        rows = [
            row("Acme", "Price", "$10/mo", "https://acme.com/pricing", "2026-12-01"),
            row("Rival", "Price", "$12/mo", "https://blog.example.org/review", "2026-12-01"),
            row("Rival", "Free plan", "", "https://docs.rival.com/plans", "2026-06-01"),
            row("Acme", "SSO", "Yes", "", "2026-12-01"),
        ]
        errors, warnings, missing, products, attributes = facts_check.check(
            rows, TODAY, 90, {"Acme": ["acme.com"], "Rival": ["rival.com"]})
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("not on the product's own site" in e for e in errors))
        self.assertTrue(any("missing or invalid source_url" in e for e in errors))
        self.assertTrue(any("190 days ago" in w for w in warnings))
        self.assertEqual(missing, ["Acme / Free plan", "Rival / SSO"])
        self.assertEqual((products, attributes), (["Acme", "Rival"], ["Price", "Free plan", "SSO"]))

    def test_render_marks_unpublished_and_unchecked(self):
        rows = [row("Acme", "Price", "$10", "https://acme.com/p", "2026-12-01"),
                row("Rival", "Free plan", "", "https://rival.com/p", "2026-12-02")]
        table = facts_check.render(rows, ["Acme", "Rival"], ["Price", "Free plan"])
        self.assertIn("$10 [1]", table)
        self.assertIn("Not published as of 2026-12-02 [2]", table)
        self.assertIn("Not checked", table)


if __name__ == "__main__":
    unittest.main()
