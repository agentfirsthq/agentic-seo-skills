#!/usr/bin/env python3
"""Index-related checks over seo_fetch.py crawl JSONL: statuses, redirects, canonicals, noindex, duplicates, sitemap hygiene, orphans.

Usage: python3 scripts/index_checks.py <crawl.jsonl> [more.jsonl ...] [--sitemap sitemap.json]
sitemap.json is the saved output of: python3 scripts/seo_fetch.py sitemap <sitemap-url>
Prints JSON: a count and up to 50 examples for every check.
"""

import argparse
import collections
import json
import urllib.parse as u


def norm(url):
    p = u.urlsplit(url or "")
    return f"{p.scheme}://{p.netloc.lower()}{p.path.rstrip('/') or '/'}" + (f"?{p.query}" if p.query else "")


ap = argparse.ArgumentParser()
ap.add_argument("crawl", nargs="+")
ap.add_argument("--sitemap")
args = ap.parse_args()
rows = [json.loads(line) for path in args.crawl for line in open(path) if line.strip()]
by_url = {norm(r["requested_url"]): r for r in rows}
ok = [r for r in rows if r["status"] == 200]
report = {}


def add(name, items):
    report[name] = {"count": len(items), "examples": items[:50]}


def canon(r):
    return norm(r["canonical"][0]) if r.get("canonical") else None


def duplicates(field):
    groups = collections.defaultdict(list)
    for r in ok:
        if r.get(field):
            groups[r[field]].append(r["final_url"])
    return [{"value": k, "urls": v} for k, v in groups.items() if len(v) > 1]


report["status_counts"] = dict(collections.Counter(str(r["status"]) for r in rows))
add("fetch_errors", [{"url": r["requested_url"], "error": r["error"]} for r in rows if r.get("error")])
add("redirects", [{"url": r["requested_url"], "final": r["final_url"], "hops": len(r["redirect_chain"]) - 1}
                  for r in rows if r["redirect_chain"]])
add("redirect_chains_over_1_hop", [{"url": r["requested_url"], "hops": len(r["redirect_chain"]) - 1}
                                   for r in rows if len(r["redirect_chain"]) > 2])
add("canonical_missing", [r["final_url"] for r in ok if not r["canonical"]])
add("canonical_multiple", [r["final_url"] for r in ok if len(r["canonical"] or []) > 1])
add("canonical_to_other_url", [{"url": r["final_url"], "canonical": r["canonical"][0]}
                               for r in ok if canon(r) and canon(r) != norm(r["final_url"])])
add("canonical_target_not_clean", [{"url": r["final_url"], "canonical": r["canonical"][0], "target_status": by_url[canon(r)]["status"]}
                                   for r in ok if canon(r) in by_url and by_url[canon(r)]["status"] != 200])
add("noindex_meta", [r["final_url"] for r in ok if "noindex" in (r["meta_robots"] or "").lower()])
add("duplicate_titles", duplicates("title"))
add("duplicate_meta_descriptions", duplicates("meta_description"))

if args.sitemap:
    listed = [norm(x["url"]) for x in json.load(open(args.sitemap))["urls"]]
    crawled = [x for x in listed if x in by_url]
    inbound = collections.Counter(norm(t) for r in rows for t in set(r.get("internal_links_out") or [])
                                  if norm(t) != norm(r["requested_url"]))
    report["sitemap_coverage"] = {"listed": len(listed), "crawled": len(crawled),
                                  "note": "orphan and non-200 results are complete only when crawled equals listed"}
    add("sitemap_non_200", [{"url": x, "status": by_url[x]["status"]} for x in crawled if by_url[x]["status"] != 200])
    add("sitemap_redirected", [x for x in crawled if by_url[x]["redirect_chain"]])
    add("sitemap_noindex", [x for x in crawled if "noindex" in (by_url[x]["meta_robots"] or "").lower()])
    add("sitemap_canonicalized_elsewhere", [{"url": x, "canonical": by_url[x]["canonical"][0]} for x in crawled
                                            if by_url[x]["status"] == 200 and canon(by_url[x]) not in (None, x)])
    add("orphan_candidates", [x for x in crawled if inbound[x] == 0])
    add("crawled_200_not_in_sitemap", [r["final_url"] for r in ok if norm(r["final_url"]) not in set(listed)])

print(json.dumps(report, indent=2))
