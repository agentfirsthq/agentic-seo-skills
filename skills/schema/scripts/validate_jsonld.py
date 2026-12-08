#!/usr/bin/env python3
"""Check JSON-LD from `seo_fetch.py page <url>` output (file or stdin) against Google's documented properties.

Prints one JSON object per issue: {level: error|warn|info, type, message}. It checks structure, not truth:
whether the values match the visible page is a separate manual check.
"""

import json
import re
import sys

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")
LOCAL_BUSINESS = {"LocalBusiness", "Restaurant", "Store", "Dentist", "Physician", "LegalService", "RealEstateAgent",
                  "AutoRepair", "HairSalon", "Hotel", "FinancialService", "ProfessionalService", "HomeAndConstructionBusiness"}
APPS = {"SoftwareApplication", "MobileApplication", "WebApplication"}
ARTICLES = {"Article", "BlogPosting", "NewsArticle"}

# type -> (required, required_one_of, recommended), from the Google Search Central pages named in SKILL.md
RULES = {
    "Organization": ([], [], ["name", "url", "logo", "sameAs"]),
    "WebSite": (["name", "url"], [], ["alternateName"]),
    "Article": ([], [], ["headline", "image", "author", "datePublished", "dateModified"]),
    "Product": (["name"], ["review", "aggregateRating", "offers"], ["image", "description", "brand", "sku"]),
    "Offer": ([], ["price", "priceSpecification"], ["priceCurrency", "availability"]),
    "BreadcrumbList": (["itemListElement"], [], []),
    "SoftwareApplication": (["name"], ["aggregateRating", "review"], ["applicationCategory", "operatingSystem", "offers"]),
    "LocalBusiness": (["name", "address"], [], ["telephone", "url", "openingHoursSpecification", "geo", "priceRange"]),
}


def nodes(data, found):
    if isinstance(data, list):
        for d in data:
            nodes(d, found)
    elif isinstance(data, dict):
        if "@type" in data:
            found.append(data)
        for v in data.values():
            if isinstance(v, (dict, list)):
                nodes(v, found)


def kinds(node):
    t = node.get("@type")
    return t if isinstance(t, list) else [t]


def rule_key(kind):
    if kind in ARTICLES:
        return "Article"
    if kind in APPS:
        return "SoftwareApplication"
    if kind in LOCAL_BUSINESS:
        return "LocalBusiness"
    return kind if kind in RULES else None


def present(node, key):
    v = node.get(key)
    return v not in (None, "", [], {})


def check_node(node, issues):
    for kind in kinds(node):
        key = rule_key(kind)
        if kind == "FAQPage":
            issues.append(("info", kind, "Google stopped showing FAQ rich results in May 2026; the markup is valid schema.org but earns no Google rich result"))
        if not key:
            continue
        required, one_of, recommended = RULES[key]
        for p in required:
            if not present(node, p):
                issues.append(("error", kind, f"missing required property {p}"))
        if one_of and not any(present(node, p) for p in one_of):
            issues.append(("error", kind, f"needs at least one of {', '.join(one_of)}"))
        for p in recommended:
            if not present(node, p):
                issues.append(("warn", kind, f"missing recommended property {p}"))
        if key == "Article":
            for p in ("datePublished", "dateModified"):
                if present(node, p) and not ISO_DATE.match(str(node[p])):
                    issues.append(("error", kind, f"{p} is not ISO 8601: {node[p]!r}"))
            authors = node.get("author")
            for a in authors if isinstance(authors, list) else [authors] if authors else []:
                if isinstance(a, str) or (isinstance(a, dict) and not a.get("name")):
                    issues.append(("warn", kind, "author should be a Person or Organization object with a name"))
        if key == "Offer" or kind == "Offer":
            price = node.get("price")
            if price is not None and not re.match(r"^\d+(\.\d+)?$", str(price)):
                issues.append(("error", kind, f"price must be a plain number, got {price!r}"))
        if key == "Product" and present(node, "offers"):
            offers = node["offers"] if isinstance(node["offers"], list) else [node["offers"]]
            if not any(isinstance(o, dict) and ("price" in o or "priceSpecification" in o or "lowPrice" in o) for o in offers):
                issues.append(("error", kind, "offers has no price"))
            if not present(node, "image"):
                issues.append(("warn", kind, "image is required for merchant listings"))
        if key == "BreadcrumbList":
            items = node.get("itemListElement") or []
            if isinstance(items, list):
                if len(items) < 2:
                    issues.append(("error", kind, "needs at least two ListItem entries"))
                positions = [i.get("position") for i in items if isinstance(i, dict)]
                if positions != list(range(1, len(items) + 1)):
                    issues.append(("error", kind, f"position values must run 1..n in order, got {positions}"))
                for n, i in enumerate(items, 1):
                    if isinstance(i, dict) and n < len(items) and not i.get("item"):
                        issues.append(("error", kind, f"ListItem {n} has no item URL"))
        if key == "Organization" and present(node, "logo"):
            logo = node["logo"]
            url = logo if isinstance(logo, str) else (logo or {}).get("url") or (logo or {}).get("contentUrl")
            if not url or not str(url).startswith("http"):
                issues.append(("warn", kind, "logo should be an absolute image URL"))
        for p in ("url",):
            if present(node, p) and isinstance(node[p], str) and not node[p].startswith("http"):
                issues.append(("warn", kind, f"{p} should be an absolute URL, got {node[p]!r}"))


def main():
    page = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else sys.stdin)
    blocks = page.get("jsonld", [])
    issues = []
    if not blocks:
        issues.append(("info", "-", "no JSON-LD blocks in the raw HTML"))
    for n, block in enumerate(blocks, 1):
        if not block.get("valid_json"):
            issues.append(("error", f"block {n}", f"invalid JSON: {block.get('error')}"))
            continue
        data = block["data"]
        ctx = data.get("@context") if isinstance(data, dict) else None
        if isinstance(data, dict) and "schema.org" not in str(ctx):
            issues.append(("error", f"block {n}", f"@context is not schema.org: {ctx!r}"))
        found = []
        nodes(data, found)
        for node in found:
            check_node(node, issues)
    seen = set()
    for level, kind, message in issues:
        if (level, kind, message) not in seen:
            seen.add((level, kind, message))
            print(json.dumps({"level": level, "type": kind, "message": message}))
    errors = sum(1 for i in seen if i[0] == "error")
    print(f"{len(blocks)} blocks, {errors} errors, {len(seen) - errors} other notes", file=sys.stderr)


if __name__ == "__main__":
    main()
