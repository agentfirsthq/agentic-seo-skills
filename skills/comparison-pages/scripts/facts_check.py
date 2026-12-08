#!/usr/bin/env python3
"""Check a comparison fact sheet and render the comparison table with dated source footnotes.

facts CSV: product, attribute, value, source_url, fetched (YYYY-MM-DD). Empty value means "not published".
Exit status 1 when any error is found, so an unsourced table is not published.
"""

import argparse
import csv
import datetime
import json
import sys
import urllib.parse


def host_ok(host, allowed):
    host = host.lower().removeprefix("www.")
    return any(host == d or host.endswith("." + d) for d in allowed)


def check(rows, today, max_age, domains):
    errors, warnings = [], []
    for n, r in enumerate(rows, 2):
        where = f"row {n} ({r['product']} / {r['attribute']})"
        url = r["source_url"]
        parsed = urllib.parse.urlparse(url)
        if not url or parsed.scheme not in ("http", "https") or not parsed.netloc:
            errors.append(f"{where}: missing or invalid source_url")
        try:
            age = (today - datetime.date.fromisoformat(r["fetched"])).days
            if age < 0:
                errors.append(f"{where}: fetched date is in the future")
            elif age > max_age:
                warnings.append(f"{where}: fetched {age} days ago, older than {max_age}; refetch")
        except ValueError:
            errors.append(f"{where}: fetched must be YYYY-MM-DD, got '{r['fetched']}'")
            age = None
        allowed = domains.get(r["product"])
        if allowed and parsed.netloc and not host_ok(parsed.netloc, allowed):
            errors.append(f"{where}: source {parsed.netloc} is not on the product's own site ({', '.join(allowed)})")
        if not allowed:
            warnings.append(f"{where}: no domain given for product, source site not checked")
    products = list(dict.fromkeys(r["product"] for r in rows))
    attributes = list(dict.fromkeys(r["attribute"] for r in rows))
    have = {(r["product"], r["attribute"]) for r in rows}
    missing = [f"{p} / {a}" for a in attributes for p in products if (p, a) not in have]
    return errors, sorted(set(warnings)), missing, products, attributes


def render(rows, products, attributes):
    cell, notes = {}, []
    for r in rows:
        notes.append(r)
        n = len(notes)
        value = r["value"] or f"Not published as of {r['fetched']}"
        cell[(r["product"], r["attribute"])] = f"{value} [{n}]"
    lines = ["| | " + " | ".join(products) + " |", "|---|" + "---|" * len(products)]
    for a in attributes:
        lines.append(f"| {a} | " + " | ".join(cell.get((p, a), "Not checked") for p in products) + " |")
    lines.append("")
    for i, r in enumerate(notes, 1):
        lines.append(f"{i}. {r['product']}, {r['attribute']}: {r['source_url']} (fetched {r['fetched']})")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("facts")
    ap.add_argument("--domains", default="", help='"Acme=acme.com,Rival=rival.com|rival.io": the only hosts allowed as source per product')
    ap.add_argument("--max-age", type=int, default=90, help="days before a fact needs a refetch (convention)")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    ap.add_argument("--table", help="write the rendered markdown table here")
    a = ap.parse_args()
    domains = {}
    for part in filter(None, a.domains.split(",")):
        name, _, doms = part.partition("=")
        domains[name.strip()] = [d.strip().lower().removeprefix("www.") for d in doms.split("|") if d.strip()]
    with open(a.facts, newline="", encoding="utf-8-sig") as f:
        rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    if not rows or not {"product", "attribute", "value", "source_url", "fetched"} <= set(rows[0]):
        sys.exit("facts CSV needs columns: product, attribute, value, source_url, fetched")
    errors, warnings, missing, products, attributes = check(rows, datetime.date.fromisoformat(a.today), a.max_age, domains)
    if a.table:
        with open(a.table, "w", encoding="utf-8") as f:
            f.write(render(rows, products, attributes) + "\n")
    print(json.dumps({"facts": len(rows), "products": products, "attributes": attributes, "errors": errors,
                      "warnings": warnings, "cells_not_checked": missing}, indent=2))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
