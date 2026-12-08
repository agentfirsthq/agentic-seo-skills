#!/usr/bin/env python3
"""Collect entity facts for a brand: names and logo as the site states them, sameAs targets, Wikidata and Wikipedia candidates.

Usage: python3 scripts/entity_check.py <origin> [--about /about] [--name "Brand"]
Needs scripts/seo_fetch.py next to it. Read-only: it only GETs public pages and the public Wikidata and Wikipedia search APIs.
"""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_fetch import follow, page  # noqa: E402

API_UA = "agentic-seo-skills/1.0 (read-only entity check)"
BLOCKS_BOTS = {403, 429, 999}


def org_nodes(result):
    found = []

    def walk(n):
        if isinstance(n, list):
            for x in n:
                walk(x)
        elif isinstance(n, dict):
            t = n.get("@type")
            types = t if isinstance(t, list) else [t]
            if any(x in ("Organization", "Corporation", "LocalBusiness", "WebSite", "Person") for x in types):
                found.append(n)
            for v in n.values():
                if isinstance(v, (dict, list)):
                    walk(v)

    for block in result.get("jsonld", []):
        if block.get("valid_json"):
            walk(block["data"])
    return found


def api(url):
    req = urllib.request.Request(url, headers={"User-Agent": API_UA})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("origin")
    ap.add_argument("--about", default="/about")
    ap.add_argument("--name", help="brand name to search for; default is the site's own name")
    a = ap.parse_args()
    origin = a.origin.rstrip("/")
    home = page(origin + "/")
    about = page(origin + a.about)
    names = {}
    for label, p in (("home", home), ("about", about)):
        if p.get("status") != 200:
            continue
        og = p.get("open_graph", {})
        if og.get("og:site_name"):
            names[f"{label} og:site_name"] = og["og:site_name"]
        if p.get("title"):
            names[f"{label} title"] = p["title"]
        for n in org_nodes(p):
            t = n.get("@type")
            if n.get("name"):
                names[f"{label} jsonld {t if isinstance(t, str) else '/'.join(t)} name"] = n["name"]
    nodes = org_nodes(home)
    same_as, logos = [], []
    for n in nodes:
        sa = n.get("sameAs") or []
        same_as += [sa] if isinstance(sa, str) else sa
        logo = n.get("logo")
        if logo:
            logos.append(logo if isinstance(logo, str) else (logo.get("url") or logo.get("contentUrl")))
    checks = []
    for url in dict.fromkeys(same_as):
        chain = follow(url)[0]
        s = chain[-1]["status"]
        checks.append({"url": url, "status": s, "final_url": chain[-1]["url"],
                       "verdict": "ok" if s == 200 else "inconclusive: site blocks bots" if s in BLOCKS_BOTS else "not found" if s in (404, 410) else "check by hand"})
    logo_checks = [{"url": l, "status": follow(urllib.parse.urljoin(origin + "/", l))[0][-1]["status"]} for l in dict.fromkeys(logos) if l]
    query = a.name or next((n["name"] for n in nodes if n.get("name")), None) or (home.get("open_graph", {}).get("og:site_name"))
    wikidata = wikipedia = None
    if query:
        q = urllib.parse.quote(query)
        wd = api(f"https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}&language=en&format=json&limit=5")
        wikidata = wd.get("error") or [{"id": r["id"], "label": r.get("label"), "description": r.get("description")} for r in wd.get("search", [])]
        wp = api(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=3&format=json")
        wikipedia = wp.get("error") or [{"title": r["title"]} for r in wp.get("query", {}).get("search", [])]
    out = {
        "origin": origin, "home_status": home.get("status"), "about_status": about.get("status"),
        "names_found": names, "distinct_names_normalized": sorted({squash(v) for k, v in names.items() if "title" not in k}),
        "organization_nodes": [{"types": n.get("@type"), "name": n.get("name"), "url": n.get("url"), "has_logo": bool(n.get("logo")),
                                "sameAs_count": len(n.get("sameAs") or [])} for n in nodes],
        "same_as_checks": checks, "logo_checks": logo_checks,
        "searched_for": query, "wikidata_candidates": wikidata, "wikipedia_candidates": wikipedia,
        "note": "candidates are search hits, not confirmed matches; a hit with the same name can be another entity",
    }
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
