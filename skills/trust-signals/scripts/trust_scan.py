#!/usr/bin/env python3
"""List trust signals found in fetched pages.

Input: a folder of JSON files, each the output of `seo_fetch.py page <url> --text`. Include the home page, the
about page if one exists, a few articles, and a money page. The script reports what is present in those files;
it does not fetch anything, and it does not score "E-E-A-T".
"""

import argparse
import json
import pathlib
import re
import sys
import urllib.parse

ARTICLE_TYPES = {"Article", "BlogPosting", "NewsArticle", "TechArticle", "ScholarlyArticle", "Report"}
SITE_LINKS = {
    "about": r"/(about|about-us|company|who-we-are|our-story)(/|$|\.)",
    "contact": r"/(contact|contact-us|support)(/|$|\.)",
    "privacy": r"/(privacy|privacy-policy)(/|$|\.)",
    "terms": r"/(terms|terms-of-service|terms-and-conditions|tos)(/|$|\.)",
    "editorial_policy": r"/(editorial|editorial-policy|editorial-guidelines|how-we-work|how-we-test|methodology|ethics|corrections|fact-check)[\w-]*(/|$|\.)",
    "authors": r"/(authors?|team|people|experts|contributors)(/|$|\.)",
    "reviews": r"/(reviews?|testimonials|customers|case-studies)(/|$|\.)",
}
SOCIAL = ("facebook.com", "twitter.com", "x.com", "linkedin.com", "instagram.com", "youtube.com", "t.me", "tiktok.com", "pinterest.com")
BYLINE = re.compile(r"\b(?:[Ww]ritten by|[Rr]eviewed by|[Bb]y|[Aa]uthor:)\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+){0,2}")
DATE_TEXT = re.compile(r"\b(?:updated|published|last modified|reviewed)\b[^.]{0,30}?(?:\d{4}-\d{2}-\d{2}|[A-Z][a-z]+\.? \d{1,2},? \d{4}|\d{1,2} [A-Z][a-z]+ \d{4})", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+\d[\d\s().-]{8,}|\(\d{3}\)\s?\d{3}[-\s]\d{4})")


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def name_of(value):
    if isinstance(value, dict):
        return value.get("name")
    if isinstance(value, list):
        return ", ".join(filter(None, (name_of(v) for v in value))) or None
    return value if isinstance(value, str) else None


def signals(page):
    url = page.get("final_url") or page.get("requested_url")
    host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    text = page.get("text", "")
    nodes = [n for j in page.get("jsonld", []) if j.get("valid_json") for n in walk(j.get("data"))]
    types = {t for n in nodes for t in ([n["@type"]] if isinstance(n.get("@type"), str) else n.get("@type") or [])}
    external = [l["url"] for l in page.get("links", [])
                if (h := urllib.parse.urlparse(l["url"]).netloc.lower().removeprefix("www.")) != host
                and not any(h == s or h.endswith("." + s) for s in SOCIAL)]
    byline = BYLINE.search(text[:1200])
    date_text = DATE_TEXT.search(text[:2500])
    author_links = [l["url"] for l in page.get("links", []) if re.search(r"/authors?/|/team/|/people/", urllib.parse.urlparse(l["url"]).path)
                    or "author" in l.get("rel", "").split()]
    return {
        "url": url, "status": page.get("status"), "is_article": bool(types & ARTICLE_TYPES),
        "jsonld_types": sorted(types),
        "author_in_jsonld": next(filter(None, (name_of(n.get("author")) for n in nodes if "author" in n)), None),
        "byline_in_text": byline.group(0) if byline else None,
        "author_links": author_links[:3],
        "date_published_jsonld": next((n["datePublished"] for n in nodes if "datePublished" in n), None),
        "date_modified_jsonld": next((n["dateModified"] for n in nodes if "dateModified" in n), None),
        "date_in_text": date_text.group(0) if date_text else None,
        "external_links": len(external), "external_link_examples": external[:5],
        "links_list_capped": len(page.get("links", [])) >= 200,
        "email_in_text": bool(EMAIL.search(text)), "phone_in_text": bool(PHONE.search(text)),
        "organization_same_as": next((n["sameAs"] for n in nodes if "sameAs" in n), None),
        "review_markup": sorted(types & {"Review", "AggregateRating", "Rating"}),
        "empty_shell_suspect": page.get("empty_shell_suspect"),
    }


def site_links(pages):
    found = {k: set() for k in SITE_LINKS}
    for p in pages:
        for l in p.get("links", []):
            path = urllib.parse.urlparse(l["url"]).path.lower()
            for k, rx in SITE_LINKS.items():
                if re.search(rx, path + "/") and urllib.parse.urlparse(l["url"]).netloc.removeprefix("www.") == urllib.parse.urlparse(
                        p.get("final_url") or "").netloc.removeprefix("www."):
                    found[k].add(l["url"])
    return {k: sorted(v)[:3] for k, v in found.items()}


def share(items, pred):
    return {"with": sum(1 for i in items if pred(i)), "of": len(items)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    a = ap.parse_args()
    pages, skipped = [], []
    for path in sorted(pathlib.Path(a.folder).glob("*.json")):
        d = json.loads(path.read_text())
        (pages if d.get("status") == 200 else skipped).append(d if d.get("status") == 200 else {"file": path.name, "status": d.get("status")})
    if not pages:
        sys.exit("no pages with status 200")
    per = [signals(p) for p in pages]
    articles = [s for s in per if s["is_article"]]
    print(json.dumps({
        "pages": per,
        "skipped": skipped,
        "site_links_found_on_pages": site_links(pages),
        "article_rollup": {
            "articles": len(articles),
            "with_author": share(articles, lambda s: s["author_in_jsonld"] or s["byline_in_text"]),
            "with_published_date": share(articles, lambda s: s["date_published_jsonld"] or s["date_in_text"]),
            "with_modified_date": share(articles, lambda s: s["date_modified_jsonld"]),
            "with_external_source": share(articles, lambda s: s["external_links"] > 0),
            "pages_with_capped_link_list": sum(1 for s in articles if s["links_list_capped"]),
        },
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
