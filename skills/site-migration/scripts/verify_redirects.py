#!/usr/bin/env python3
"""Check a redirect map against the live old URLs: first hop, hop count, final URL, final status, canonical, noindex.

Usage: python3 scripts/verify_redirects.py map.csv --out .seo/crawl/site-migration-<host>-<date>.jsonl [--limit 500] [--delay 1]
map.csv has a header row with the columns old_url,new_url. Resumable: URLs already in --out are skipped.
Needs scripts/seo_fetch.py next to this file.
"""

import argparse
import collections
import csv
import json
import os
import time

import seo_fetch


def norm(url):
    return (url or "").split("#")[0].rstrip("/").lower()


def problems(row, new_url):
    chain = row["redirect_chain"]
    found = []
    if not chain:
        found.append("no redirect")
    else:
        if chain[0]["status"] not in (301, 308):
            found.append(f"first hop is {chain[0]['status']}, not 301 or 308")
        if len(chain) > 2:
            found.append(f"{len(chain) - 1} hops")
    if row["status"] != 200:
        found.append(f"final status {row['status']}")
    if norm(row["final_url"]) != norm(new_url):
        found.append("final URL differs from the map")
    if row.get("canonical") and norm(row["canonical"][0]) != norm(row["final_url"]):
        found.append("canonical points elsewhere")
    if "noindex" in (row.get("meta_robots") or "").lower() or "noindex" in row["headers"].get("x-robots-tag", "").lower():
        found.append("noindex")
    return found


ap = argparse.ArgumentParser()
ap.add_argument("map")
ap.add_argument("--out", required=True)
ap.add_argument("--limit", type=int, default=500)
ap.add_argument("--delay", type=float, default=1.0)
args = ap.parse_args()
pairs = [(r["old_url"].strip(), r["new_url"].strip()) for r in csv.DictReader(open(args.map, newline=""))][:args.limit]
done = set()
if os.path.exists(args.out):
    done = {json.loads(line)["old_url"] for line in open(args.out) if line.strip()}
with open(args.out, "a") as out:
    for i, (old, new) in enumerate(pairs, 1):
        if old in done:
            continue
        row = seo_fetch.page(old)
        out.write(json.dumps({"old_url": old, "new_url": new, "final_url": row["final_url"], "status": row["status"],
                              "problems": problems(row, new)}) + "\n")
        out.flush()
        print(f"{i}/{len(pairs)} {row['status']} {old}", flush=True)
        time.sleep(args.delay)
results = [json.loads(line) for line in open(args.out) if line.strip()]
counts = collections.Counter(p for r in results for p in r["problems"])
print(json.dumps({"checked": len(results), "clean": sum(1 for r in results if not r["problems"]),
                  "problem_counts": dict(counts.most_common()),
                  "examples": [r for r in results if r["problems"]][:20]}, indent=2))
