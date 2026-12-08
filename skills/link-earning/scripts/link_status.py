#!/usr/bin/env python3
"""List a page's outbound links with their live status, to find confirmed dead links worth proposing a replacement for.

Usage: python3 scripts/link_status.py <page-url> [--limit 60]
Needs scripts/seo_fetch.py next to it. Only 404, 410 and DNS or connection failures count as dead; 401, 403, 429,
999 and 5xx mean the target blocks bots or is down for now, so they are reported as inconclusive.
"""

import argparse
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_fetch import follow, page  # noqa: E402

DEAD = {404, 410}
INCONCLUSIVE = {401, 403, 429, 999, 500, 502, 503, 504}


def verdict(status, error):
    if status in DEAD:
        return "dead"
    if status is None:
        return "dead_or_unreachable" if error and any(w in error for w in ("Name or service", "nodename", "getaddrinfo", "Errno 8", "Errno -2")) else "unreachable"
    if status == 200:
        return "ok"
    return "inconclusive" if status in INCONCLUSIVE else "check by hand"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url")
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--delay", type=float, default=0.5)
    a = ap.parse_args()
    src = page(a.url)
    if src.get("status") != 200:
        sys.exit(f"source page returned {src.get('status')} {src.get('error')}")
    host = urllib.parse.urlparse(src["final_url"]).netloc
    seen, rows = set(), []
    for link in src.get("links", []):
        u = link["url"].split("#")[0]
        if urllib.parse.urlparse(u).netloc in (host, "") or not u.startswith("http") or u in seen:
            continue
        seen.add(u)
        if len(rows) >= a.limit:
            break
        chain = follow(u)[0]
        last = chain[-1]
        rows.append({"url": u, "anchor": link["text"], "rel": link["rel"], "status": last["status"], "final_url": last["url"],
                     "hops": len(chain) - 1, "verdict": verdict(last["status"], last["error"]), "error": last["error"]})
        time.sleep(a.delay)
    out = {"source": src["final_url"], "external_links_checked": len(rows),
           "dead": [r for r in rows if r["verdict"].startswith("dead")],
           "inconclusive": [r["url"] for r in rows if r["verdict"] in ("inconclusive", "unreachable", "check by hand")],
           "all": rows}
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
