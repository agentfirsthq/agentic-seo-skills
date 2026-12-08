#!/usr/bin/env python3
"""Count crawl issues per template from one or more seo_fetch.py crawl JSONL files.

Template = first path segment of the final URL (a convention; edit tpl() for other site shapes).
Usage: python3 scripts/aggregate.py .seo/crawl/example.com-2026-12-08.jsonl [more.jsonl ...]
"""

import collections
import json
import sys
import urllib.parse as u

rows = [json.loads(line) for path in sys.argv[1:] for line in open(path) if line.strip()]
ok = [r for r in rows if r["status"] == 200]
tpl = lambda r: "/" + (u.urlparse(r["final_url"] or r["requested_url"]).path.split("/")[1:2] or [""])[0]
titles = collections.Counter(r["title"] for r in ok if r["title"])
checks = {
    "not 200 or fetch error": (rows, lambda r: r["status"] != 200),
    "redirected": (rows, lambda r: bool(r["redirect_chain"])),
    "redirect chain over 1 hop": (rows, lambda r: len(r["redirect_chain"]) > 2),
    "noindex in meta robots": (ok, lambda r: "noindex" in (r["meta_robots"] or "").lower()),
    "canonical differs from URL": (ok, lambda r: bool(r["canonical"]) and r["canonical"][0] != r["final_url"]),
    "no canonical": (ok, lambda r: not r["canonical"]),
    "more than one canonical": (ok, lambda r: len(r["canonical"] or []) > 1),
    "no title": (ok, lambda r: not r["title"]),
    "duplicate title": (ok, lambda r: bool(r["title"]) and titles[r["title"]] > 1),
    "no meta description": (ok, lambda r: not r["meta_description"]),
    "h1 count is not 1": (ok, lambda r: r["h1_count"] != 1),
    "empty shell suspect": (ok, lambda r: r["empty_shell_suspect"]),
    "no JSON-LD": (ok, lambda r: not r["jsonld"]),
}
print(f"pages {len(rows)}, status 200: {len(ok)}")
print("pages per template:", dict(collections.Counter(tpl(r) for r in rows).most_common(15)))
for name, (pool, test) in checks.items():
    found = collections.Counter(tpl(r) for r in pool if test(r))
    if found:
        print(f"{name}: {sum(found.values())} of {len(pool)}; by template {dict(found.most_common(8))}")
