import unittest

import topics


def rows(spec):
    out = []
    for domain, url, title in spec:
        r = {"domain": domain, "url": url, "title": title}
        r["terms"] = topics.page_terms(r, set())
        out.append(r)
    return out


SPEC = [
    ("acme.com", "https://acme.com/blog/invoice-template", "Invoice template | Acme"),
    ("rival.com", "https://rival.com/templates/invoice-templates", "Invoice templates"),
    ("rival.com", "https://rival.com/blog/how-to-write-an-invoice", "How to write an invoice"),
    ("other.com", "https://other.com/blog/invoice-template-word", "Invoice template Word"),
    ("rival.com", "https://rival.com/blog/payroll-tax-calendar", "Payroll tax calendar"),
    ("other.com", "https://other.com/blog/payroll-tax-dates", "Payroll tax dates"),
    ("other.com", "https://other.com/blog/late-fees", "Late fees on unpaid bills"),
]


class TopicsTest(unittest.TestCase):
    def test_brand_and_generic_words_dropped(self):
        self.assertEqual(topics.page_terms({"domain": "acme.com", "url": "https://acme.com/blog/best-acme-guide", "title": "Invoice | Acme"}, set()),
                         ["invoice"])

    def test_gap_and_covered(self):
        data = rows(SPEC)
        out = {t["topic"]: t for t in topics.compare(data, topics.group(data), "acme.com")}
        self.assertEqual(out["invoice"]["status"], "covered")
        self.assertEqual(out["invoice"]["own_pages"], 1)
        payroll = next(t for k, t in out.items() if "payroll" in k)
        self.assertEqual((payroll["status"], payroll["competitor_domains"]), ("gap", 2))

    def test_page_types(self):
        data = rows(SPEC + [("rival.com", f"https://rival.com/vs/x{i}", "x") for i in range(5)])
        types = {t["page_type"]: t for t in topics.page_types(data, "acme.com")}
        self.assertEqual(types["vs"]["status"], "missing")

    def test_ranked_volume_unknown_stays_unknown(self):
        out = [{"topic": "payroll tax"}]
        topics.ranked_evidence(out, [{"keyword": "payroll taxes 2026", "volume": ""}])
        self.assertEqual((out[0]["ranked_keywords"], out[0]["ranked_volume_known_sum"]), (1, None))


if __name__ == "__main__":
    unittest.main()
