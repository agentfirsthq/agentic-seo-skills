#!/usr/bin/env python3
"""Decide which rows of a dataset have enough unique data to become indexable pages, and pick a review sample.

A field "adds unique value" only when its values differ between rows: the share of distinct values among
filled rows must be at least --min-unique-share. Rows are then judged on how many such fields they fill.
Verdicts: index (publish and list in the sitemap), noindex (publish for users, keep out of the index),
skip (do not publish: missing key, duplicate key, or a missing required field).
"""

import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict

EMPTY = {"", "n/a", "na", "-", "--", "none", "null", "unknown", "tbd", "todo"}


def filled(value):
    return (value or "").strip().lower() not in EMPTY


def analyze(rows, key, required, min_fields, min_unique_fields, min_unique_share):
    fields = [f for f in rows[0] if f != key]
    stats = {}
    for f in fields:
        values = [r[f].strip().lower() for r in rows if filled(r[f])]
        stats[f] = {"fill_rate": round(len(values) / len(rows), 3),
                    "unique_share": round(len(set(values)) / len(values), 3) if values else 0.0}
        stats[f]["adds_unique_value"] = stats[f]["unique_share"] >= min_unique_share and len(values) > 0
    unique_fields = [f for f in fields if stats[f]["adds_unique_value"]]
    key_counts = Counter(r[key].strip() for r in rows)
    fingerprint = defaultdict(list)
    for r in rows:
        fingerprint[tuple(r[f].strip().lower() for f in fields)].append(r[key])
    dup_rows = {k for group in fingerprint.values() if len(group) > 1 for k in group}
    verdicts = []
    for r in rows:
        k = r[key].strip()
        n_filled = sum(1 for f in fields if filled(r[f]))
        n_unique = sum(1 for f in unique_fields if filled(r[f]))
        missing = [f for f in required if not filled(r.get(f))]
        if not k or key_counts[k] > 1:
            verdict, reason = "skip", "empty or duplicate key"
        elif missing:
            verdict, reason = "skip", "missing required: " + ",".join(missing)
        elif k in dup_rows:
            verdict, reason = "noindex", "all fields identical to another row"
        elif n_filled < min_fields or n_unique < min_unique_fields:
            verdict, reason = "noindex", f"{n_filled} filled fields (min {min_fields}), {n_unique} unique-value fields (min {min_unique_fields})"
        else:
            verdict, reason = "index", ""
        verdicts.append({"key": k, "filled_fields": n_filled, "unique_value_fields": n_unique, "verdict": verdict, "reason": reason})
    return stats, verdicts


def pick_sample(verdicts, n, seed):
    """Weakest and strongest rows that would be indexed, the median, then seeded random rows from the rest."""
    pool = [v for v in verdicts if v["verdict"] != "skip"]
    pool.sort(key=lambda v: (v["unique_value_fields"], v["filled_fields"], v["key"]))
    if not pool:
        return []
    picks = [pool[0], pool[len(pool) // 2], pool[-1]]
    rest = [v for v in pool if v not in picks]
    random.Random(seed).shuffle(rest)
    out = []
    for v in picks + rest:
        if v not in out:
            out.append(v)
        if len(out) == n:
            break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("data")
    ap.add_argument("--key", required=True, help="column that becomes the URL slug")
    ap.add_argument("--required", default="", help="comma-separated columns every page must have")
    ap.add_argument("--min-fields", type=int, default=6, help="filled fields a page needs (a starting point; tune from the review sample)")
    ap.add_argument("--min-unique-fields", type=int, default=3)
    ap.add_argument("--min-unique-share", type=float, default=0.2)
    ap.add_argument("--sample", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", help="write verdicts CSV here")
    a = ap.parse_args()
    with open(a.data, newline="", encoding="utf-8-sig") as f:
        rows = [{(k or "").strip(): (v or "") for k, v in r.items()} for r in csv.DictReader(f)]
    if not rows or a.key not in rows[0]:
        sys.exit(f"dataset is empty or has no '{a.key}' column")
    required = [c.strip() for c in a.required.split(",") if c.strip()]
    unknown = [c for c in required if c not in rows[0]]
    if unknown:
        sys.exit("required columns not in dataset: " + ", ".join(unknown))
    stats, verdicts = analyze(rows, a.key, required, a.min_fields, a.min_unique_fields, a.min_unique_share)
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(verdicts[0]))
            w.writeheader()
            w.writerows(verdicts)
    counts = Counter(v["verdict"] for v in verdicts)
    print(json.dumps({
        "rows": len(rows), "verdicts": dict(counts),
        "index_share": round(counts["index"] / len(rows), 3),
        "fields": stats,
        "fields_without_unique_value": [f for f, s in stats.items() if not s["adds_unique_value"]],
        "review_sample": pick_sample(verdicts, a.sample, a.seed),
    }, indent=2))


if __name__ == "__main__":
    main()
