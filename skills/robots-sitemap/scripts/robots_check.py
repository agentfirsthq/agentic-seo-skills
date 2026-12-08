#!/usr/bin/env python3
"""Lint a saved robots.txt and test paths with Google's matching rules (longest rule wins, allow wins ties, * and $ wildcards).

Usage: python3 scripts/robots_check.py robots.txt --agents Googlebot Bingbot GPTBot --paths / /blog/ /assets/app.js
Save the file first: curl -sL https://example.com/robots.txt -o robots.txt
Rules: https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt
"""

import argparse
import json

from seo_fetch import allowed, parse_robots, rules_for

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--agents", nargs="*", default=["Googlebot", "Bingbot"])
ap.add_argument("--paths", nargs="*", default=["/"])
args = ap.parse_args()
body = open(args.file, encoding="utf-8", errors="replace").read()
groups, issues, sitemaps = parse_robots(body)
result = {"bytes": len(body.encode()), "over_google_limit_500KiB": len(body.encode()) > 500 * 1024,
          "groups": len(groups), "sitemaps": sitemaps, "issues": issues, "checks": {}}
for agent in args.agents:
    token, rules = rules_for(groups, agent)
    result["checks"][agent] = {"group_used": token, "paths": {p: allowed(rules, p) for p in args.paths}}
print(json.dumps(result, indent=2))
