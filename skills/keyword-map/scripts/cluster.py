#!/usr/bin/env python3
"""Cluster keywords and map each cluster to existing pages.

keywords CSV: keyword (required); volume, intent, serp_urls (top result URLs separated by |).
pages CSV:    url, title (optional: h1).
gsc CSV:      query, page, impressions (optional: clicks); a Search Console export with both dimensions.

Method per keyword pair: if both rows have serp_urls, they join when they share at least --min-overlap
result URLs; otherwise they join when the Jaccard similarity of their stemmed content words is at
least --min-jaccard. A keyword joins the best-scoring existing cluster head, or starts a new cluster.
"""

import argparse
import csv
import json
import re
import sys
import urllib.parse
from collections import Counter, defaultdict

STOP = set("a an and are as at be by can do does for from how i in is it my of on or the to what when where which who why with your you vs".split())


def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokens(text):
    return frozenset(stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP)


def norm_url(url):
    p = urllib.parse.urlparse(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    return f"{host}{p.path.rstrip('/')}" if host else url.strip().rstrip("/")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    return rows


def to_int(raw):
    raw = (raw or "").replace(",", "")
    return int(float(raw)) if re.fullmatch(r"\d+(\.\d+)?", raw) else None


def load_keywords(path):
    out, seen = [], set()
    for r in read(path):
        kw = " ".join(r.get("keyword", "").lower().split())
        if not kw or kw in seen:
            continue
        seen.add(kw)
        urls = frozenset(norm_url(u) for u in r.get("serp_urls", "").split("|") if u.strip())
        out.append({"keyword": kw, "volume": to_int(r.get("volume")), "intent": r.get("intent", "").lower(),
                    "serp": urls, "tokens": tokens(kw)})
    out.sort(key=lambda k: (-(k["volume"] if k["volume"] is not None else -1), len(k["keyword"]), k["keyword"]))
    return out


def similarity(a, b, min_overlap, min_jaccard):
    """Return (score, method) when a and b belong together, else None."""
    if a["serp"] and b["serp"]:
        overlap = len(a["serp"] & b["serp"])
        return (overlap, "serp") if overlap >= min_overlap else None
    if not a["tokens"] or not b["tokens"]:
        return None
    jac = len(a["tokens"] & b["tokens"]) / len(a["tokens"] | b["tokens"])
    return (jac, "terms") if jac >= min_jaccard else None


def cluster(keywords, min_overlap=3, min_jaccard=0.5):
    clusters = []
    for kw in keywords:
        best = None
        for c in clusters:
            hit = similarity(c["head"], kw, min_overlap, min_jaccard)
            if hit and (best is None or (hit[1] == "serp", hit[0]) > (best[1][1] == "serp", best[1][0])):
                best = (c, hit)
        if best:
            best[0]["members"].append(kw)
            best[0]["methods"].add(best[1][1])
        else:
            clusters.append({"head": kw, "members": [kw], "methods": set()})
    return clusters


def page_tokens(page):
    slug = urllib.parse.urlparse(page["url"]).path.replace("/", " ").replace("-", " ").replace("_", " ")
    return tokens(f"{page.get('title', '')} {page.get('h1', '')} {slug}")


def map_pages(clusters, pages, gsc, min_title_match, min_share, min_impressions):
    gsc_by_query = defaultdict(lambda: defaultdict(int))
    for r in gsc:
        impressions = to_int(r.get("impressions")) or 0
        gsc_by_query[" ".join(r.get("query", "").lower().split())][norm_url(r.get("page", ""))] += impressions
    ptoks = [(p, page_tokens(p)) for p in pages]
    matched_pages = set()
    for c in clusters:
        head_tokens = c["head"]["tokens"]
        by_title = {}
        for p, t in ptoks:
            if head_tokens and len(head_tokens & t) / len(head_tokens) >= min_title_match:
                by_title[norm_url(p["url"])] = p["url"]
        impressions = defaultdict(int)
        for m in c["members"]:
            for page, n in gsc_by_query.get(m["keyword"], {}).items():
                impressions[page] += n
        total = sum(impressions.values())
        by_gsc = {pg: n for pg, n in impressions.items() if n > 0}
        strong = [pg for pg, n in by_gsc.items() if total and n / total >= min_share and n >= min_impressions]
        c["pages_title"] = sorted(by_title)
        c["pages_gsc"] = {pg: n for pg, n in sorted(by_gsc.items(), key=lambda x: -x[1])}
        c["gsc_total"] = total
        urls = {pg for pg in by_gsc} | set(by_title)
        c["pages"] = sorted(urls)
        matched_pages |= urls
        if gsc and total and len(strong) >= 2:
            c["status"] = "cannibalized"
        elif len(by_title) >= 2 and len(strong) < 2:
            c["status"] = "possible-cannibalization" if not (gsc and total) else "covered"
        elif urls:
            c["status"] = "covered"
        else:
            c["status"] = "no-page" if pages or gsc else "unknown"
    return matched_pages


def slugify(text):
    return "-".join(re.findall(r"[a-z0-9]+", text.lower()))


def rows_out(clusters):
    out = []
    for i, c in enumerate(clusters, 1):
        vols = [m["volume"] for m in c["members"] if m["volume"] is not None]
        intents = Counter(m["intent"] for m in c["members"] if m["intent"])
        top = intents.most_common(2)
        intent = "" if not top else ("mixed" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0])
        method = "+".join(sorted(c["methods"])) or "single"
        evidence = []
        if c["pages_gsc"]:
            evidence.append("gsc impressions: " + "; ".join(f"{p}={n}" for p, n in c["pages_gsc"].items()))
        if c["pages_title"]:
            evidence.append("title/url match: " + "; ".join(c["pages_title"]))
        out.append({
            "cluster_id": i, "head": c["head"]["keyword"], "keyword_count": len(c["members"]),
            "keywords": "|".join(m["keyword"] for m in c["members"]),
            "volume_known_sum": sum(vols) if vols else "", "volume_unknown_count": len(c["members"]) - len(vols),
            "intent": intent, "cluster_method": method, "status": c["status"],
            "pages": "|".join(c["pages"]), "evidence": " / ".join(evidence),
            "suggested_slug": slugify(c["head"]["keyword"]) if c["status"] == "no-page" else "",
        })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("keywords")
    ap.add_argument("--pages")
    ap.add_argument("--gsc")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-overlap", type=int, default=3, help="shared top-result URLs to join (default 3, a convention)")
    ap.add_argument("--min-jaccard", type=float, default=0.5)
    ap.add_argument("--min-title-match", type=float, default=0.75, help="share of the head's words found in a page title, H1 and slug")
    ap.add_argument("--min-share", type=float, default=0.2, help="share of cluster impressions for a page to count in cannibalization")
    ap.add_argument("--min-impressions", type=int, default=10)
    a = ap.parse_args()
    keywords = load_keywords(a.keywords)
    if not keywords:
        sys.exit("no keywords read; the CSV needs a 'keyword' column")
    pages = read(a.pages) if a.pages else []
    gsc = read(a.gsc) if a.gsc else []
    clusters = cluster(keywords, a.min_overlap, a.min_jaccard)
    matched = map_pages(clusters, pages, gsc, a.min_title_match, a.min_share, a.min_impressions)
    rows = rows_out(clusters)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    orphans = sorted({norm_url(p["url"]) for p in pages} - {norm_url(u) for u in matched})
    print(json.dumps({
        "keywords": len(keywords), "clusters": len(rows),
        "by_status": dict(Counter(r["status"] for r in rows)),
        "by_method": dict(Counter(r["cluster_method"] for r in rows)),
        "pages_without_cluster": orphans,
        "thresholds": {"min_overlap": a.min_overlap, "min_jaccard": a.min_jaccard, "min_title_match": a.min_title_match,
                       "min_share": a.min_share, "min_impressions": a.min_impressions},
    }, indent=2))


if __name__ == "__main__":
    main()
