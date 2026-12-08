import unittest

import cluster


def kw(keyword, volume=None, serp=()):
    return {"keyword": keyword, "volume": volume, "intent": "", "serp": frozenset(serp), "tokens": cluster.tokens(keyword)}


class ClusterTest(unittest.TestCase):
    def test_terms_cluster_singular_plural(self):
        got = cluster.cluster([kw("trail running shoes", 900), kw("trail running shoe"), kw("yoga mat")])
        self.assertEqual([len(c["members"]) for c in got], [2, 1])

    def test_serp_overlap_beats_words(self):
        a = kw("running shoes", 900, ["a.com/1", "b.com/2", "c.com/3", "d.com/4"])
        b = kw("sneakers for jogging", 100, ["a.com/1", "b.com/2", "c.com/3", "x.com/9"])
        c = kw("running shoes sale", 50, ["z.com/1", "y.com/2", "w.com/3", "v.com/4"])
        got = cluster.cluster([a, b, c])
        self.assertEqual(sorted(len(x["members"]) for x in got), [1, 2])
        self.assertEqual(got[0]["methods"], {"serp"})

    def test_cannibalization_from_gsc_and_missing_page(self):
        clusters = cluster.cluster([kw("trail running shoes", 900), kw("yoga mat", 100)])
        pages = [{"url": "https://x.com/trail-shoes", "title": "Trail running shoes"},
                 {"url": "https://x.com/blog/best-trail-running-shoes", "title": "Best trail running shoes"}]
        gsc = [{"query": "trail running shoes", "page": "https://x.com/trail-shoes", "impressions": "300"},
               {"query": "trail running shoes", "page": "https://x.com/blog/best-trail-running-shoes", "impressions": "200"}]
        cluster.map_pages(clusters, pages, gsc, 0.75, 0.2, 10)
        status = {c["head"]["keyword"]: c["status"] for c in clusters}
        self.assertEqual(status, {"trail running shoes": "cannibalized", "yoga mat": "no-page"})

    def test_title_only_two_pages_is_possible_not_confirmed(self):
        clusters = cluster.cluster([kw("trail running shoes")])
        pages = [{"url": "https://x.com/a", "title": "Trail running shoes"}, {"url": "https://x.com/b", "title": "Trail running shoes guide"}]
        cluster.map_pages(clusters, pages, [], 0.75, 0.2, 10)
        self.assertEqual(clusters[0]["status"], "possible-cannibalization")

    def test_same_page_from_gsc_and_title_counts_once(self):
        clusters = cluster.cluster([kw("trail running shoes")])
        pages = [{"url": "https://www.x.com/trail-shoes/", "title": "Trail running shoes"}]
        gsc = [{"query": "trail running shoes", "page": "https://x.com/trail-shoes", "impressions": "50"}]
        cluster.map_pages(clusters, pages, gsc, 0.75, 0.2, 10)
        self.assertEqual(clusters[0]["pages"], ["x.com/trail-shoes"])
        self.assertEqual(clusters[0]["status"], "covered")

    def test_no_inventory_is_unknown(self):
        clusters = cluster.cluster([kw("yoga mat")])
        cluster.map_pages(clusters, [], [], 0.75, 0.2, 10)
        self.assertEqual(clusters[0]["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
