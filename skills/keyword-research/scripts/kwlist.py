#!/usr/bin/env python3
"""Merge raw keyword candidates into one deduplicated CSV with a first-pass intent label.

Input CSV columns: keyword, source (required); volume, volume_source, intent, notes (optional).
Volume is copied only when the input provides it; it is never estimated.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter

COLUMNS = ["keyword", "intent", "intent_basis", "source", "volume", "volume_source", "notes"]

TRANSACTIONAL = r"\b(buy|price|prices|pricing|cheap|cheapest|discount|coupon|order|for sale|near me|hire|quote|free trial|subscribe|download|install)\b"
COMMERCIAL = r"\b(best|top|review|reviews|vs|versus|alternative|alternatives|compare|comparison|compared|cost|worth it|recommended)\b"
INFORMATIONAL = r"^(how|what|why|when|where|who|which|is|are|can|does|do|should)\b|\b(guide|tutorial|examples?|ideas|tips|meaning|definition|explained|checklist|template|templates|learn)\b"


def normalize(keyword):
    keyword = keyword.lower().replace("’", "'")
    keyword = re.sub(r"[^\w\s'+#.-]", " ", keyword)
    return " ".join(keyword.split()).strip(" .-")


def classify(keyword, brands):
    if any(b and re.search(rf"\b{re.escape(b)}\b", keyword) for b in brands):
        return "navigational"
    for intent, pattern in (("transactional", TRANSACTIONAL), ("commercial", COMMERCIAL), ("informational", INFORMATIONAL)):
        if re.search(pattern, keyword):
            return intent
    return "unclassified"


def parse_volume(raw):
    raw = (raw or "").strip().replace(",", "")
    return int(float(raw)) if re.fullmatch(r"\d+(\.\d+)?", raw) else ""


def build(rows, brands):
    merged, order, dropped = {}, [], 0
    for row in rows:
        keyword = normalize(row.get("keyword", ""))
        if not keyword:
            continue
        key = " ".join(sorted(keyword.split()))
        volume = parse_volume(row.get("volume"))
        item = merged.get(key)
        if item is None:
            intent = (row.get("intent") or "").strip().lower()
            basis = "given" if intent else "pattern"
            if not intent:
                intent = classify(keyword, brands)
                basis = "pattern" if intent != "unclassified" else "none"
            merged[key] = item = {"keyword": keyword, "intent": intent, "intent_basis": basis, "sources": [],
                                  "volume": volume, "volume_source": row.get("volume_source", "") if volume != "" else "",
                                  "notes": row.get("notes", "")}
            order.append(key)
        else:
            dropped += 1
            note = row.get("notes", "").strip()
            if note and note not in item["notes"]:
                item["notes"] = f'{item["notes"]}; {note}' if item["notes"] else note
            if item["volume"] == "" and volume != "":
                item["volume"], item["volume_source"] = volume, row.get("volume_source", "")
        source = (row.get("source") or "unknown").strip()
        if source not in item["sources"]:
            item["sources"].append(source)
    out = []
    for key in order:
        item = merged[key]
        out.append({**item, "source": "|".join(item["sources"])})
    return out, dropped


def summary(rows, dropped):
    return {
        "keywords": len(rows),
        "duplicates_merged": dropped,
        "by_intent": dict(Counter(r["intent"] for r in rows)),
        "by_source": dict(Counter(s for r in rows for s in r["source"].split("|"))),
        "volume_known": sum(1 for r in rows if r["volume"] != ""),
        "volume_unknown": sum(1 for r in rows if r["volume"] == ""),
        "needs_intent_review": sum(1 for r in rows if r["intent_basis"] != "given"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("candidates")
    ap.add_argument("--out", required=True)
    ap.add_argument("--brands", default="", help="comma-separated brand names; queries containing one are navigational")
    a = ap.parse_args()
    with open(a.candidates, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if rows and "keyword" not in rows[0]:
        sys.exit("input needs a 'keyword' column")
    brands = [b.strip().lower() for b in a.brands.split(",") if b.strip()]
    out, dropped = build(rows, brands)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(out)
    print(json.dumps(summary(out, dropped), indent=2))


if __name__ == "__main__":
    main()
