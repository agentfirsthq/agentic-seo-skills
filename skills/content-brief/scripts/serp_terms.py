#!/usr/bin/env python3
"""Summarize what the top results for a query have in common.

Input: a folder of JSON files, each the output of `seo_fetch.py page <url> --text` for one result.
Output (JSON): headings grouped across pages, questions, frequent terms, and word counts as context.
"""

import argparse
import json
import math
import pathlib
import re
import statistics
import sys
from collections import Counter, defaultdict

STOP = set("""a about after all also an and any are as at be been but by can do does for from get has have how i if in into is it its
just more most my no not of on one or other our out over so some than that the their them then there these they this to up us was we
what when where which who why will with you your""".split())


def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def head_tokens(text):
    return frozenset(stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and not w.isdigit())


def group_headings(pages, min_jaccard=0.5):
    """Greedy grouping of H2/H3 headings across pages; one vote per page per group."""
    groups = []
    for pi, page in enumerate(pages):
        for h in page["headings"]:
            text = h["text"].strip().rstrip("\u00b6#").strip()
            if h["level"] not in ("h2", "h3") or not text:
                continue
            toks = head_tokens(text)
            if not toks:
                continue
            for g in groups:
                if len(toks & g["tokens"]) / len(toks | g["tokens"]) >= min_jaccard:
                    g["pages"].add(pi)
                    g["texts"][text] += 1
                    break
            else:
                groups.append({"tokens": toks, "pages": {pi}, "texts": Counter({text: 1})})
    return groups


def terms(pages, size):
    df = defaultdict(set)
    for pi, page in enumerate(pages):
        words = re.findall(r"[a-z0-9][a-z0-9'-]*", page["text"].lower())
        seen = set()
        for i, w in enumerate(words):
            if w in STOP or len(w) < 3:
                continue
            seen.add(w)
            if i + 1 < len(words) and words[i + 1] not in STOP and len(words[i + 1]) >= 3:
                seen.add(f"{w} {words[i + 1]}")
        for t in seen:
            df[t].add(pi)
    return df


def questions(pages):
    found = defaultdict(set)
    for pi, page in enumerate(pages):
        cands = [h["text"] for h in page["headings"] if h["text"].strip().endswith("?")]
        cands += [s.strip() for s in re.findall(r"[^.?!]{8,140}\?", page["text"])]
        for q in cands:
            if len(q.split()) <= 20:
                found[" ".join(q.lower().split())].add(pi)
    return found


def summarize(pages, min_share=0.5, top_terms=40):
    n = len(pages)
    need = max(2, math.ceil(n * min_share))
    groups = group_headings(pages)
    common = sorted((g for g in groups if len(g["pages"]) >= need), key=lambda g: -len(g["pages"]))
    unique = [g for g in groups if len(g["pages"]) == 1]
    df = terms(pages, n)
    freq = sorted(((t, len(p)) for t, p in df.items() if len(p) >= need), key=lambda x: (-x[1], -len(x[0].split()), x[0]))
    qs = sorted(((q, len(p)) for q, p in questions(pages).items()), key=lambda x: -x[1])
    wcs = [p["word_count"] for p in pages if p["word_count"]]
    return {
        "pages_used": n,
        "votes_needed_for_common": need,
        "common_headings": [{"heading": g["texts"].most_common(1)[0][0], "pages": len(g["pages"]),
                             "variants": list(g["texts"])[:4]} for g in common],
        "single_page_headings": [{"heading": g["texts"].most_common(1)[0][0], "page": pages[next(iter(g["pages"]))]["url"]}
                                 for g in unique][:40],
        "common_terms": [{"term": t, "pages": c} for t, c in freq[:top_terms]],
        "questions": [{"question": q, "pages": c} for q, c in qs[:30]],
        "word_count_context_only": {"min": min(wcs), "median": int(statistics.median(wcs)), "max": max(wcs)} if wcs else None,
    }


def load(folder):
    pages, skipped = [], []
    for path in sorted(pathlib.Path(folder).glob("*.json")):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            skipped.append({"file": path.name, "reason": f"bad json: {e}"})
            continue
        if data.get("status") != 200 or not data.get("text"):
            skipped.append({"file": path.name, "reason": f"status {data.get('status')} or no text", "url": data.get("final_url")})
            continue
        pages.append({"url": data.get("final_url") or data.get("requested_url"), "headings": data.get("headings", []),
                      "text": data["text"], "word_count": data.get("word_count", 0),
                      "empty_shell_suspect": data.get("empty_shell_suspect")})
    return pages, skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    ap.add_argument("--min-share", type=float, default=0.5, help="share of pages that must contain an item for it to be common")
    a = ap.parse_args()
    pages, skipped = load(a.folder)
    if len(pages) < 3:
        sys.exit(f"only {len(pages)} usable pages; need at least 3 (skipped: {json.dumps(skipped)})")
    out = summarize(pages, a.min_share)
    out["skipped"] = skipped
    out["empty_shell_pages"] = [p["url"] for p in pages if p["empty_shell_suspect"]]
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
