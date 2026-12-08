#!/usr/bin/env python3
"""Find what in a page may be outdated, and which topics the current top results cover that the page does not.

Input: page.json from `seo_fetch.py page <url> --text`; optional --serp folder of the same JSON for top results.
"""

import argparse
import datetime
import json
import math
import pathlib
import re
import sys

STOP = set("""a about after all also an and any are as at be been but by can do does for from how i if in into is it its just more
most my no not of on one or other our out over so some than that the their them then there these they this to up us was we what when
where which who why will with you your""".split())
RELATIVE = r"\b(latest|newest|new|recently|currently|current|upcoming|this year|last year|next year|right now|today|as of|so far|to date)\b"
PRICE = r"(?:[$€£]\s?\d[\d,.]*(?:\s?/\s?(?:month|mo|year|yr|user|seat)\b)?|\b\d[\d,.]*\s?(?:USD|EUR|GBP)\b)"
VERSION = r"\b(?:v(?:ersion)?\s?\d+(?:\.\d+){0,2}|\d+\.\d+(?:\.\d+)+)\b"


def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def toks(text):
    return frozenset(stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and not w.isdigit())


def context(text, m, width=60):
    return text[max(0, m.start() - width):m.end() + width].replace("\n", " ").strip()


def scan_text(text, year):
    out = {"years": [], "prices": [], "versions": [], "relative_time": []}
    for m in re.finditer(r"\b(19[89]\d|20\d{2})\b", text):
        y = int(m.group(1))
        if y <= year + 1:
            out["years"].append({"year": y, "age": year - y, "context": context(text, m)})
    for key, rx, flags in (("prices", PRICE, 0), ("versions", VERSION, re.I), ("relative_time", RELATIVE, re.I)):
        for m in re.finditer(rx, text, flags):
            out[key].append({"text": m.group(0), "context": context(text, m)})
    out["years"] = [y for y in out["years"] if y["age"] >= 1]
    return out


def serp_gaps(page_headings, page_text, serp_pages, min_share=0.5, min_jaccard=0.5):
    own = [toks(h["text"]) for h in page_headings if h["level"] in ("h2", "h3")]
    own_text = toks(page_text)
    groups = []
    for pi, sp in enumerate(serp_pages):
        for h in sp["headings"]:
            text = h["text"].strip().rstrip("¶#").strip()
            t = toks(text)
            if h["level"] not in ("h2", "h3") or not t:
                continue
            for g in groups:
                if len(t & g["tokens"]) / len(t | g["tokens"]) >= min_jaccard:
                    g["pages"].add(pi)
                    break
            else:
                groups.append({"tokens": t, "pages": {pi}, "text": text})
    need = max(2, math.ceil(len(serp_pages) * min_share))
    gaps = []
    for g in sorted(groups, key=lambda g: -len(g["pages"])):
        if len(g["pages"]) < need:
            continue
        in_heading = any(len(g["tokens"] & o) / len(g["tokens"] | o) >= min_jaccard for o in own)
        in_text = len(g["tokens"] & own_text) / len(g["tokens"]) >= 0.8
        if not in_heading:
            gaps.append({"topic": g["text"], "serp_pages": len(g["pages"]),
                         "mentioned_in_page_text": in_text})
    return {"serp_pages_used": len(serp_pages), "votes_needed": need, "topics_not_in_page_headings": gaps}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("page_json")
    ap.add_argument("--serp", help="folder with seo_fetch page JSON of the top results")
    ap.add_argument("--year", type=int, default=datetime.date.today().year)
    a = ap.parse_args()
    page = json.loads(pathlib.Path(a.page_json).read_text())
    if page.get("status") != 200 or not page.get("text"):
        sys.exit(f"page not usable: status {page.get('status')}")
    text = page["text"]
    out = {
        "url": page.get("final_url"),
        "reference_year": a.year,
        "title": page.get("title"),
        "h1": [h["text"] for h in page.get("headings", []) if h["level"] == "h1"],
        "first_words": " ".join(text.split()[:80]),
        "word_count": page.get("word_count"),
        "header_last_modified": (page.get("headers") or {}).get("last-modified"),
        "jsonld_dates": [{k: j["data"].get(k) for k in ("datePublished", "dateModified")}
                         for j in page.get("jsonld", []) if j.get("valid_json") and isinstance(j.get("data"), dict)
                         and ("datePublished" in j["data"] or "dateModified" in j["data"])],
        "title_has_year": [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", page.get("title") or "")],
        "signals": scan_text(text, a.year),
    }
    if a.serp:
        serp = []
        for path in sorted(pathlib.Path(a.serp).glob("*.json")):
            d = json.loads(path.read_text())
            if d.get("status") == 200 and d.get("headings"):
                serp.append({"url": d.get("final_url"), "headings": d["headings"]})
        out["serp"] = serp_gaps(page.get("headings", []), text, serp) if len(serp) >= 3 else {"error": f"{len(serp)} usable SERP pages, need 3"}
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
