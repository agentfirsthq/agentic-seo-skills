#!/usr/bin/env python3
"""Internal link graph from a `seo_fetch.py crawl` JSONL file, plus sentence finder for link placement.

  link_graph.py graph crawl.jsonl --home https://example.com/ [--money /pricing /signup] [--weak 3]
  link_graph.py mentions page.json --terms "term one" "term two" [--max 5]

`graph` counts unique linking pages per URL, click depth from the home page (BFS), orphans and weak money pages.
`mentions` reads `seo_fetch.py page <url> --text` output and prints sentences that already contain a term.
The weak-link threshold is a convention, not a Google rule.
"""

import argparse
import json
import re
import sys
import urllib.parse
from collections import deque


def norm(url):
    p = urllib.parse.urlsplit(url.strip())
    path = p.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), path, p.query, ""))


def load(path):
    rows = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                rows[norm(r["requested_url"])] = r
    return rows


def build(rows):
    redirect = {u: norm(r["final_url"]) for u, r in rows.items() if r.get("final_url") and norm(r["final_url"]) != u}
    live = {u for u, r in rows.items() if r.get("status") == 200 and u not in redirect}
    edges = {u: set() for u in live}
    to_redirect, uncrawled = {}, set()
    for src, r in rows.items():
        if src not in live:
            continue
        for raw in r.get("internal_links_out") or []:
            dst = norm(raw)
            if dst in redirect:
                to_redirect.setdefault(src, set()).add(dst)
                dst = redirect[dst]
            if dst == src:
                continue
            if dst in live:
                edges[src].add(dst)
            else:
                uncrawled.add(dst)
    return live, edges, to_redirect, uncrawled


def graph(a):
    rows = load(a.crawl)
    live, edges, to_redirect, uncrawled = build(rows)
    home = norm(a.home)
    inlinks = {u: set() for u in live}
    for src, dsts in edges.items():
        for d in dsts:
            inlinks[d].add(src)
    depth = {home: 0} if home in live else {}
    queue = deque(depth)
    while queue:
        u = queue.popleft()
        for d in edges.get(u, ()):
            if d not in depth:
                depth[d] = depth[u] + 1
                queue.append(d)
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(home))
    money = [norm(m if m.startswith("http") else origin + m) for m in a.money]
    out = {
        "crawled_ok": len(live), "crawl_rows": len(rows),
        "home_found": home in live,
        "note": "inlink counts are lower bounds when the crawl was capped; a page linked only from uncrawled pages shows as an orphan",
        "pages": sorted(({"url": u, "inlinks": len(inlinks[u]), "depth": depth.get(u), "outlinks": len(edges[u])} for u in live),
                        key=lambda x: (x["inlinks"], x["url"])),
        "orphans": sorted(u for u in live if not inlinks[u] and u != home),
        "unreachable_from_home": sorted(u for u in live if u not in depth),
        "links_to_redirects": {s: sorted(d) for s, d in to_redirect.items()},
        "linked_but_not_crawled": len(uncrawled),
        "money": [{"url": m, "crawled": m in live, "inlinks": len(inlinks.get(m, ())), "depth": depth.get(m),
                   "weak": m in live and len(inlinks[m]) < a.weak, "linked_from": sorted(inlinks.get(m, ()))[:10]} for m in money],
        "weak_threshold": a.weak,
    }
    json.dump(out, sys.stdout, indent=2)
    print()


def mentions(a):
    page = json.load(open(a.page))
    text = page.get("text") or ""
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])", text)
    existing = {l["url"] for l in page.get("links", [])}
    out = []
    for term in a.terms:
        pat = re.compile(r"\b" + re.escape(term) + r"\b", re.I)
        hits = [s.strip() for s in sentences if pat.search(s) and 40 <= len(s) <= 400]
        out.append({"term": term, "sentences": hits[: a.max]})
    json.dump({"source": page.get("final_url"), "word_count": page.get("word_count"),
               "links_already_on_page": len(existing), "matches": out}, sys.stdout, indent=2, ensure_ascii=False)
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("graph")
    g.add_argument("crawl")
    g.add_argument("--home", required=True)
    g.add_argument("--money", nargs="*", default=[])
    g.add_argument("--weak", type=int, default=3, help="inlinks below this count as weak (convention)")
    m = sub.add_parser("mentions")
    m.add_argument("page")
    m.add_argument("--terms", nargs="+", required=True)
    m.add_argument("--max", type=int, default=5)
    a = ap.parse_args()
    graph(a) if a.cmd == "graph" else mentions(a)


if __name__ == "__main__":
    main()
