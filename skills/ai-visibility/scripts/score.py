#!/usr/bin/env python3
"""Fill and score AI-visibility run files stored in .seo/ai-visibility/<date>.json.

  score.py enrich run.json            set brand_mentioned, brand_cited, competitors_mentioned from answer_text and cited_urls
  score.py report run.json [--prev previous.json]   mention, citation and recommendation share per engine, and the change vs the previous run

Run file: {"run_date", "brand": [names], "domain", "competitors": [names], "records": [{"question", "engine", "mode",
"answer_text", "cited_urls", "brand_mentioned", "brand_cited", "brand_recommended", "competitors_mentioned"}]}.
brand_recommended is a judgment the agent writes (true/false); enrich never sets it.
"""

import argparse
import json
import re
import sys
import urllib.parse
from collections import Counter, defaultdict


def host(url):
    h = urllib.parse.urlparse(url if "//" in url else "//" + url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def mentions(text, names):
    return [n for n in names if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text or "", re.I)]


def enrich(path):
    run = json.load(open(path))
    domain = host(run["domain"])
    for r in run["records"]:
        r["brand_mentioned"] = bool(mentions(r.get("answer_text", ""), run["brand"]))
        hosts = {host(u) for u in r.get("cited_urls") or []}
        r["brand_cited"] = any(h == domain or h.endswith("." + domain) for h in hosts)
        r["competitors_mentioned"] = mentions(r.get("answer_text", ""), run.get("competitors", []))
        r.setdefault("brand_recommended", None)
    json.dump(run, open(path, "w"), indent=2, ensure_ascii=False)
    print(f"enriched {len(run['records'])} records in {path}", file=sys.stderr)


def share(records, key):
    judged = [r for r in records if r.get(key) is not None]
    return (sum(1 for r in judged if r[key]) / len(judged) if judged else None), len(judged)


def per_engine(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["engine"], r["mode"])].append(r)
    out = {}
    for k, rs in groups.items():
        out[k] = {"n": len(rs)}
        for key in ("brand_mentioned", "brand_cited", "brand_recommended"):
            value, n = share(rs, key)
            out[k][key] = value
            out[k][key + "_n"] = n
    return out


def pct(v):
    return "n/a" if v is None else f"{v * 100:.0f}%"


def report(a):
    run = json.load(open(a.run))
    recs = run["records"]
    unscored = [r for r in recs if r.get("brand_mentioned") is None]
    if unscored:
        sys.exit(f"{len(unscored)} records have no brand_mentioned; run `score.py enrich` first")
    prev = json.load(open(a.prev)) if a.prev else None
    if prev:
        common = {r["question"] for r in recs} & {r["question"] for r in prev["records"]}
        cur_recs = [r for r in recs if r["question"] in common]
        prev_recs = [r for r in prev["records"] if r["question"] in common]
        print(f"comparing {len(common)} questions present in both runs ({run['run_date']} vs {prev['run_date']})\n")
    else:
        cur_recs, prev_recs = recs, []
    cur, old = per_engine(cur_recs), per_engine(prev_recs)
    print(f"{'engine':14} {'mode':7} {'n':>3}  {'mentioned':>9} {'cited':>6} {'recommended':>12}   change in points (mention / cited / recommended)")
    for (engine, mode), v in sorted(cur.items()):
        line = f"{engine:14} {mode:7} {v['n']:>3}  {pct(v['brand_mentioned']):>9} {pct(v['brand_cited']):>6} {pct(v['brand_recommended']):>12}"
        o = old.get((engine, mode))
        if o:
            deltas = []
            for key in ("brand_mentioned", "brand_cited", "brand_recommended"):
                deltas.append("n/a" if v[key] is None or o[key] is None else f"{(v[key] - o[key]) * 100:+.0f}")
            line += "   " + " / ".join(deltas)
        elif prev:
            line += "   not in previous run"
        print(line)
    judged_missing = sum(1 for r in cur_recs if r.get("brand_recommended") is None)
    if judged_missing:
        print(f"\n{judged_missing} records have brand_recommended unset; the recommended share counts judged records only")
    cited = Counter(host(u) for r in cur_recs for u in set(r.get("cited_urls") or []))
    print("\nmost cited domains:", ", ".join(f"{d} ({n})" for d, n in cited.most_common(8)) or "none")
    comp = Counter(c for r in cur_recs for c in r.get("competitors_mentioned") or [])
    print("competitor mentions:", ", ".join(f"{c} ({n})" for c, n in comp.most_common()) or "none")
    if prev:
        key = lambda rs: {(r["question"], r["engine"]): r for r in rs}  # noqa: E731
        k_cur, k_old = key(cur_recs), key(prev_recs)
        gained = [q for q, e in k_cur if (q, e) in k_old and k_cur[(q, e)]["brand_mentioned"] and not k_old[(q, e)]["brand_mentioned"]]
        lost = [q for q, e in k_cur if (q, e) in k_old and not k_cur[(q, e)]["brand_mentioned"] and k_old[(q, e)]["brand_mentioned"]]
        print(f"\nquestion-engine pairs where the brand appeared: {len(gained)}; stopped appearing: {len(lost)}")
        for q in lost:
            print("  lost:", q)
    print("\nnote: one run per question is a sample; AI answers vary between runs, so treat changes under ~10 points as noise unless repeated")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enrich")
    e.add_argument("run")
    r = sub.add_parser("report")
    r.add_argument("run")
    r.add_argument("--prev")
    a = ap.parse_args()
    enrich(a.run) if a.cmd == "enrich" else report(a)


if __name__ == "__main__":
    main()
