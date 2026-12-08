#!/usr/bin/env python3
"""Lint titles and meta descriptions in a CSV: length, estimated pixel width, duplicates, query and brand placement.

  lint.py lint pages.csv [--brand Name] [--out result.csv]   columns: url, title, meta_description; optional: query
  lint.py gsc pages.csv                                      Search Console Pages export: pages ranked by clicks missed vs the median CTR at the same position
Pixel widths are Arial advance widths at 20 px (title) and 14 px (description): a convention, not a Google rule.
"""

import argparse
import csv
import re
import sys
from collections import Counter

ARIAL = {
    " ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191, "(": 333, ")": 333,
    "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278, ":": 278, ";": 278, "=": 584, "?": 556,
    "@": 1015, "_": 556, "|": 260, "–": 556, "—": 1000, "·": 278,
    "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556, "h": 556, "i": 222, "j": 222,
    "k": 500, "l": 222, "m": 833, "n": 556, "o": 556, "p": 556, "q": 556, "r": 333, "s": 500, "t": 278,
    "u": 556, "v": 500, "w": 722, "x": 500, "y": 500, "z": 500,
    "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778, "H": 722, "I": 278, "J": 500,
    "K": 667, "L": 556, "M": 833, "N": 722, "O": 778, "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611,
    "U": 722, "V": 667, "W": 944, "X": 667, "Y": 667, "Z": 611,
}
TITLE_PX_LIMIT = 600
DESC_PX_LIMIT = 920


def pixel_width(text, size):
    return round(sum(ARIAL.get(c, 556) for c in text) * size / 1000)


def tokens(text):
    return re.findall(r"\w+", text.lower())


def brand_position(title, brand):
    if not brand:
        return None
    low, b = title.lower(), brand.lower()
    if b not in low:
        return "absent"
    if low.startswith(b):
        return "start"
    if low.rstrip().endswith(b):
        return "end"
    return "middle"


def lint(rows, brand=None):
    titles = Counter(r["title"].strip().lower() for r in rows if r.get("title", "").strip())
    descs = Counter(r["meta_description"].strip().lower() for r in rows if r.get("meta_description", "").strip())
    out = []
    for r in rows:
        title = (r.get("title") or "").strip()
        desc = (r.get("meta_description") or "").strip()
        flags = []
        if not title:
            flags.append("title_missing")
        else:
            if pixel_width(title, 20) > TITLE_PX_LIMIT:
                flags.append("title_wider_than_600px")
            if titles[title.lower()] > 1:
                flags.append("title_duplicate")
        if not desc:
            flags.append("description_missing")
        else:
            if pixel_width(desc, 14) > DESC_PX_LIMIT:
                flags.append("description_wider_than_920px")
            if descs[desc.lower()] > 1:
                flags.append("description_duplicate")
        query = (r.get("query") or "").strip()
        if query and title:
            q = tokens(query)
            t = tokens(title)
            if not all(w in t for w in q):
                flags.append("query_words_missing_from_title")
            elif title.lower().find(q[0]) > 40:
                flags.append("query_starts_after_char_40")
        pos = brand_position(title, brand) if title else None
        if pos == "absent" or pos == "middle":
            flags.append(f"brand_{pos}")
        out.append({
            "url": r.get("url", ""),
            "title_chars": len(title), "title_px": pixel_width(title, 20),
            "desc_chars": len(desc), "desc_px": pixel_width(desc, 14),
            "brand_position": pos or "", "flags": ";".join(flags),
        })
    return out


def num(value):
    return float(str(value).replace("%", "").replace(",", "").strip() or 0)


def gsc_priority(path, min_impressions=100):
    from statistics import median

    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [{k.strip().lower(): v for k, v in r.items()} for r in csv.DictReader(f)]
    key = next(k for k in rows[0] if k in ("page", "top pages", "pages", "url"))
    pages = [{"page": r[key], "clicks": num(r["clicks"]), "impressions": num(r["impressions"]), "position": num(r["position"])}
             for r in rows if num(r["impressions"]) >= min_impressions]
    bands = {}
    for p in pages:
        p["ctr"] = p["clicks"] / p["impressions"]
        bands.setdefault(max(1, round(p["position"])), []).append(p["ctr"])
    out = []
    for p in pages:
        band = bands[max(1, round(p["position"]))]
        if len(band) < 3:
            continue
        expected = median(band)
        p["median_ctr_same_position"] = round(expected, 4)
        p["missed_clicks"] = round(max(0.0, expected * p["impressions"] - p["clicks"]), 1)
        out.append(p)
    return sorted(out, key=lambda p: -p["missed_clicks"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    li = sub.add_parser("lint")
    li.add_argument("csv_in")
    li.add_argument("--brand", help="brand text expected at the start or end of the title")
    li.add_argument("--out", help="write the result CSV here instead of stdout")
    g = sub.add_parser("gsc")
    g.add_argument("csv_in")
    g.add_argument("--min-impressions", type=int, default=100)
    a = ap.parse_args()
    if a.cmd == "gsc":
        w = csv.writer(sys.stdout)
        w.writerow(["page", "impressions", "clicks", "position", "median_ctr_same_position", "missed_clicks"])
        for p in gsc_priority(a.csv_in, a.min_impressions):
            w.writerow([p["page"], p["impressions"], p["clicks"], p["position"], p["median_ctr_same_position"], p["missed_clicks"]])
        return
    with open(a.csv_in, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    result = lint(rows, a.brand)
    fh = open(a.out, "w", newline="", encoding="utf-8") if a.out else sys.stdout
    w = csv.DictWriter(fh, fieldnames=list(result[0].keys()) if result else ["url"])
    w.writeheader()
    w.writerows(result)
    print(f"{len(result)} rows, {sum(1 for r in result if r['flags'])} with flags", file=sys.stderr)


if __name__ == "__main__":
    main()
