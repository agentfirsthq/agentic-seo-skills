#!/usr/bin/env python3
"""Group a URL and title inventory into topics and compare competitors with the own site.

inventory CSV: domain, url (required); title (optional, improves topics). Build it from sitemaps and a crawl.
ranked CSV (optional): domain, keyword, position, volume (volume may be blank).
Tokenization and stemming are English; for other Latin-script languages pass --ignore for noise words.
"""

import argparse
import csv
import json
import re
import sys
import urllib.parse
from collections import Counter, defaultdict

STOP = set("""a an and are as at be by can do does for from how i in is it my of on or the to what when where which who why with your you
vs about all new""".split())
GENERIC = set("""guide guides best top blog post posts article articles page pages free online tips tip ideas list
example examples tool tools software app apps platform complete ultimate beginner beginners step steps use using home index
amp html php htm www com""".split())


def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def host_label(domain):
    parts = domain.lower().removeprefix("www.").split(".")
    return parts[-2] if len(parts) >= 2 else parts[0]


def page_terms(row, ignore):
    brand = host_label(row["domain"])
    path = urllib.parse.urlparse(row["url"]).path
    slug = path.strip("/").split("/")[-1] if path.strip("/") else ""
    title = re.split(r"\s[|–—-]\s", row.get("title", ""))[0]
    words = [w for w in re.findall(r"[a-z0-9]+", f"{title} {slug.replace('-', ' ').replace('_', ' ')}".lower())]
    out, seen = [], set()
    for w in words:
        s = stem(w)
        if w in STOP or w in GENERIC or s in GENERIC or w == brand or s == brand or w in ignore or w.isdigit() or len(w) < 3:
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def page_type(url):
    segs = [s for s in urllib.parse.urlparse(url).path.split("/") if s]
    if not segs:
        return "(home)"
    return segs[0].lower() if len(segs) > 1 else "(top-level)"


def candidates(rows):
    cand = defaultdict(set)
    for i, r in enumerate(rows):
        terms = r["terms"]
        for t in terms:
            cand[t].add(i)
        for a, b in zip(terms, terms[1:]):
            cand[f"{a} {b}"].add(i)
    return cand


def group(rows, min_pages=2):
    """Greedy cover: terms seen on more domains, then more pages, then longer, claim pages first."""
    cand = candidates(rows)
    order = sorted(cand, key=lambda t: (-len({rows[i]["domain"] for i in cand[t]}), -len(cand[t]), -len(t.split()), t))
    assigned, topics = {}, []
    for t in order:
        free = [i for i in cand[t] if i not in assigned]
        if len(free) < min_pages:
            continue
        for i in free:
            assigned[i] = t
        topics.append({"topic": t, "pages": free})
    return topics


def compare(rows, topics, own, min_domains=2):
    out = []
    for t in topics:
        per = Counter(rows[i]["domain"] for i in t["pages"])
        own_pages = [rows[i]["url"] for i in t["pages"] if rows[i]["domain"] == own]
        comp = {d: n for d, n in per.items() if d != own}
        avg = sum(comp.values()) / len(comp) if comp else 0
        if own_pages:
            status = "thin" if avg >= 3 and len(own_pages) * 3 <= avg else "covered"
        else:
            status = "gap" if len(comp) >= min_domains else "single-competitor"
        out.append({
            "topic": t["topic"], "status": status, "competitor_domains": len(comp), "competitor_pages": sum(comp.values()),
            "own_pages": len(own_pages), "per_domain": dict(per.most_common()),
            "examples": [f'{rows[i]["url"]} | {rows[i]["title"]}' for i in t["pages"] if rows[i]["domain"] != own][:5],
            "own_urls": own_pages[:5],
        })
    out.sort(key=lambda x: (x["status"] != "gap", -x["competitor_domains"], -x["competitor_pages"], x["topic"]))
    return out


def page_types(rows, own, min_pages=5):
    by = defaultdict(Counter)
    for r in rows:
        by[r["domain"]][page_type(r["url"])] += 1
    types = {t for c in by.values() for t in c}
    out = []
    for t in sorted(types):
        comp = {d: c[t] for d, c in by.items() if d != own and c[t] >= min_pages}
        if comp:
            out.append({"page_type": t, "own_pages": by[own][t], "competitors_with_5_plus": comp,
                        "status": "missing" if by[own][t] == 0 else ("thin" if by[own][t] * 3 <= max(comp.values()) else "present")})
    return sorted(out, key=lambda x: (x["status"] == "present", -len(x["competitors_with_5_plus"])))


def ranked_evidence(topics_out, ranked):
    for t in topics_out:
        need = set(t["topic"].split())
        hits = [r for r in ranked if need <= {stem(w) for w in re.findall(r"[a-z0-9]+", r["keyword"].lower())}]
        vols = [int(float(r["volume"])) for r in hits if re.fullmatch(r"\d+(\.\d+)?", (r.get("volume") or "").strip())]
        t["ranked_keywords"] = len(hits)
        t["ranked_volume_known_sum"] = sum(vols) if vols else None
        t["ranked_volume_unknown_count"] = len(hits) - len(vols)


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inventory")
    ap.add_argument("--own", required=True, help="the own site's domain exactly as written in the inventory")
    ap.add_argument("--ranked")
    ap.add_argument("--min-pages", type=int, default=2)
    ap.add_argument("--min-domains", type=int, default=2)
    ap.add_argument("--ignore", default="", help="comma-separated extra words to drop")
    ap.add_argument("--out", required=True, help="CSV of topics")
    a = ap.parse_args()
    ignore = {w.strip().lower() for w in a.ignore.split(",") if w.strip()}
    rows = [r for r in read(a.inventory) if r.get("domain") and r.get("url")]
    for r in rows:
        r["domain"] = r["domain"].lower().removeprefix("www.")
        r.setdefault("title", "")
        r["terms"] = page_terms(r, ignore)
    own = a.own.lower().removeprefix("www.")
    if not any(r["domain"] == own for r in rows):
        sys.exit(f"no inventory rows for own domain {own}; add the own site's URLs first")
    topics_out = compare(rows, group(rows, a.min_pages), own, a.min_domains)
    if a.ranked:
        ranked_evidence(topics_out, read(a.ranked))
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        cols = ["topic", "status", "competitor_domains", "competitor_pages", "own_pages", "ranked_keywords",
                "ranked_volume_known_sum", "ranked_volume_unknown_count", "examples", "own_urls"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for t in topics_out:
            w.writerow({**t, "examples": " ; ".join(t["examples"]), "own_urls": " ; ".join(t["own_urls"])})
    print(json.dumps({
        "pages": len(rows), "domains": dict(Counter(r["domain"] for r in rows)), "topics": len(topics_out),
        "by_status": dict(Counter(t["status"] for t in topics_out)),
        "unassigned_pages": sum(1 for r in rows if not r["terms"]),
        "page_types": page_types(rows, own),
    }, indent=2))


if __name__ == "__main__":
    main()
