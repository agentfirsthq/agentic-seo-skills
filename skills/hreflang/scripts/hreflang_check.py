#!/usr/bin/env python3
"""Validate hreflang sets: codes, self reference, return links, x-default, canonical agreement, target status.

Usage:
  python3 scripts/hreflang_check.py https://example.com/en/ https://example.com/de/pricing   # HTML tags and Link headers
  python3 scripts/hreflang_check.py --sitemap https://example.com/sitemap.xml --max-targets 50 # xhtml:link entries
Needs scripts/seo_fetch.py next to this file. Rules: https://developers.google.com/search/docs/specialty/international/localized-versions
"""

import argparse
import json
import re
import time
import xml.etree.ElementTree as ET

import seo_fetch

ISO_639_1 = set("""aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el
en eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj
kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj
om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts
tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu""".split())
RESERVED_REGIONS = {"UK", "EU", "UN"}


def norm(url):
    return (url or "").split("#")[0].rstrip("/").lower()


def code_problem(code):
    if code == "x-default":
        return None
    parts = code.split("-")
    if not re.fullmatch(r"[A-Za-z]{2}", parts[0]) or parts[0].lower() not in ISO_639_1:
        return "language is not an ISO 639-1 code (a region alone is invalid)"
    rest = parts[1:]
    if rest and re.fullmatch(r"[A-Za-z]{4}", rest[0]):
        rest = rest[1:]
    if len(rest) > 1 or (rest and not re.fullmatch(r"[A-Za-z]{2}", rest[0])):
        return "region is not a 2-letter ISO 3166-1 code (for example es-419 is unsupported)"
    if rest and rest[0].upper() in RESERVED_REGIONS:
        return f"region {rest[0].upper()} is reserved and ignored by Google"
    return None


def header_alternates(link_header):
    out = []
    for part in (link_header or "").split(","):
        href = re.search(r"<([^>]+)>", part)
        lang = re.search(r'hreflang="?([\w-]+)"?', part)
        if href and lang and 'rel="alternate"' in part.replace("'", '"'):
            out.append((lang.group(1), href.group(1)))
    return out


def page_set(url, delay):
    row = seo_fetch.page(url)
    time.sleep(delay)
    entries = [(h["hreflang"], h["href"]) for h in row.get("hreflang", [])]
    entries += header_alternates(row.get("headers", {}).get("link"))
    return row, entries


def check(sets, rows):
    issues = []
    add = lambda url, problem, **extra: issues.append({"url": url, "problem": problem, **extra})
    for url, entries in sets.items():
        if not entries:
            add(url, "no hreflang annotations found")
            continue
        codes = [c for c, _ in entries]
        if not any(norm(h) == norm(url) for _, h in entries):
            add(url, "no self reference")
        if "x-default" not in codes:
            add(url, "no x-default (recommended)")
        for code, href in entries:
            if (problem := code_problem(code)):
                add(url, problem, hreflang=code)
            if not re.match(r"https?://", href):
                add(url, "href is not fully qualified", href=href)
            back = sets.get(href)
            if back is not None and norm(href) != norm(url) and not any(norm(h) == norm(url) for _, h in back):
                add(url, "target does not link back (tags are ignored)", target=href)
        by_code = {}
        for code, href in entries:
            by_code.setdefault(code.lower(), set()).add(norm(href))
        for code, hrefs in by_code.items():
            if len(hrefs) > 1:
                add(url, "same hreflang points to different URLs", hreflang=code)
    for url, row in rows.items():
        if row.get("status") != 200 or row.get("redirect_chain"):
            add(url, "target is not a clean 200", status=row.get("status"), final=row.get("final_url"))
        elif row.get("canonical") and norm(row["canonical"][0]) != norm(row["final_url"]):
            add(url, "canonical points elsewhere; hreflang belongs on canonical URLs", canonical=row["canonical"][0])
        if "noindex" in (row.get("meta_robots") or "").lower():
            add(url, "target is noindex")
    return issues


ap = argparse.ArgumentParser()
ap.add_argument("urls", nargs="*")
ap.add_argument("--sitemap")
ap.add_argument("--max-targets", type=int, default=50)
ap.add_argument("--delay", type=float, default=1.0)
args = ap.parse_args()
sets, rows = {}, {}
if args.sitemap:
    _, _, body, _ = seo_fetch.http_get(args.sitemap)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
    for node in ET.fromstring(body.encode()).findall("s:url", ns):
        loc = node.find("s:loc", ns).text.strip()
        sets[loc] = [(a.get("hreflang"), a.get("href")) for a in node.findall("x:link", ns) if a.get("rel") == "alternate"]
    targets = list({h for e in sets.values() for _, h in e})[:args.max_targets]
    for target in targets:
        rows[target] = seo_fetch.page(target)
        time.sleep(args.delay)
else:
    queue = list(args.urls)
    while queue and len(rows) < args.max_targets:
        url = queue.pop(0)
        if url in rows:
            continue
        rows[url], sets[url] = page_set(url, args.delay)
        queue += [h for _, h in sets[url] if h not in rows and h not in queue]
print(json.dumps({"pages_fetched": len(rows), "issues": check(sets, rows), "sets": {u: e for u, e in sets.items()}}, indent=2))
