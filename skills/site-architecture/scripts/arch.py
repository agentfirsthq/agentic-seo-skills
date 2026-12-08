#!/usr/bin/env python3
"""Site structure facts from a `seo_fetch.py crawl` JSONL file: click depth, URL tree, URL hygiene, parameter traps.

Usage: python3 scripts/arch.py crawl.jsonl --home https://example.com/ [--deep 3] [--tree-depth 2]
Depth is BFS over internal_links_out from the home page. The --deep and URL-length limits are conventions.
"""

import argparse
import json
import re
import sys
import urllib.parse
from collections import Counter, deque

LONG_URL = 100


def norm(url):
    p = urllib.parse.urlsplit(url.strip())
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/") or "/", p.query, ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("crawl")
    ap.add_argument("--home", required=True)
    ap.add_argument("--deep", type=int, default=3, help="pages deeper than this many clicks are listed")
    ap.add_argument("--tree-depth", type=int, default=2, help="path segments shown in the tree")
    a = ap.parse_args()

    rows = {}
    for line in open(a.crawl):
        if line.strip():
            r = json.loads(line)
            rows[norm(r["requested_url"])] = r
    redirect = {u: norm(r["final_url"]) for u, r in rows.items() if r.get("final_url") and norm(r["final_url"]) != u}
    live = {u: r for u, r in rows.items() if r.get("status") == 200 and u not in redirect}
    home = norm(a.home)

    depth = {home: 0} if home in live else {}
    queue = deque(depth)
    while queue:
        u = queue.popleft()
        for raw in live[u].get("internal_links_out") or []:
            d = redirect.get(norm(raw), norm(raw))
            if d in live and d not in depth:
                depth[d] = depth[u] + 1
                queue.append(d)

    hist = Counter(depth.values())
    tree = Counter()
    params = Counter()
    param_urls = []
    hygiene = {"uppercase_in_path": [], "underscore_in_path": [], "longer_than_100": [], "non_ascii": [], "file_extension": []}
    for u in live:
        p = urllib.parse.urlsplit(u)
        segs = [s for s in p.path.split("/") if s]
        tree["/" + "/".join(segs[: a.tree_depth])] += 1
        if p.query:
            param_urls.append(u)
            for k, _ in urllib.parse.parse_qsl(p.query, keep_blank_values=True):
                params[k] += 1
        if re.search(r"[A-Z]", p.path):
            hygiene["uppercase_in_path"].append(u)
        if "_" in p.path:
            hygiene["underscore_in_path"].append(u)
        if len(u) > LONG_URL:
            hygiene["longer_than_100"].append(u)
        if re.search(r"%[0-9A-Fa-f]{2}", p.path) or not p.path.isascii():
            hygiene["non_ascii"].append(u)
        if re.search(r"\.(html?|php|aspx?)$", p.path):
            hygiene["file_extension"].append(u)
    breadcrumbs = sum(1 for r in live.values() if "BreadcrumbList" in sum((t or [] for t in r.get("jsonld") or []), []))
    out = {
        "crawled_ok": len(live), "reachable_from_home": len(depth), "home_found": home in live,
        "depth_histogram": {str(k): hist[k] for k in sorted(hist)},
        "deeper_than_limit": sorted(((u, d) for u, d in depth.items() if d > a.deep), key=lambda x: -x[1])[:50],
        "unreachable_from_home": sorted(u for u in live if u not in depth)[:50],
        "tree_counts": dict(sorted(tree.items())),
        "parameter_urls": len(param_urls), "parameter_urls_share": round(len(param_urls) / len(live), 3) if live else 0,
        "parameter_keys": params.most_common(15), "parameter_examples": param_urls[:10],
        "hygiene": {k: {"count": len(v), "examples": v[:5]} for k, v in hygiene.items()},
        "breadcrumb_schema_share": round(breadcrumbs / len(live), 3) if live else 0,
        "pages_without_title": sum(1 for r in live.values() if not r.get("title")),
        "note": "partial crawls understate depth for pages whose linking pages were not crawled",
    }
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
