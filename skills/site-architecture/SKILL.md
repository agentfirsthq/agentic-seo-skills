---
name: site-architecture
description: Audits URL structure, click depth from the home page, hub and category pages, breadcrumbs and faceted or parameter URL traps from a crawl, and proposes a target structure as a tree. Use when the user asks to plan or fix site structure, URL structure, site hierarchy, category pages, click depth, faceted navigation, crawl budget traps, or how to organize a new site's pages.
license: MIT
metadata:
  version: "1.0"
---

# Site architecture

Measures how the site is actually organized (URL paths, clicks from the home page, hubs, breadcrumbs, parameter URLs) and proposes the structure it should have, drawn as a tree with the changes needed to get there. The owner gets numbers for the current state and an ordered list of structural fixes.

## Inputs

- The origin, the home URL and the 5 to 10 pages that earn or should earn revenue (money pages), from the user or `.seo/context.md`.
- What the site sells or teaches and the topics its audience searches for, from `.seo/context.md`. If missing, ask for the product, audience and money pages.
- Whether the site uses faceted navigation (filters, sorting) and how a change is deployed.
- A crawl file `.seo/crawl/<host>-<YYYY-MM-DD>.jsonl`; make one if missing.

## Data

- Crawl: `python3 scripts/seo_fetch.py crawl <sitemap-url-or-home> --out .seo/crawl/<host>-<date>.jsonl --limit 500 --delay 1`.
- Sitemap URL list for comparison: `python3 scripts/seo_fetch.py sitemap <sitemap-url>`.
- Structure facts: `python3 scripts/arch.py <crawl.jsonl> --home <home-url> --deep 3 --tree-depth 2`. It prints depth histogram, the pages deeper than the limit, tree counts per path prefix, parameter URLs and keys, URL hygiene counts and the share of pages with `BreadcrumbList`.
- Robots rules for parameter patterns: `python3 scripts/seo_fetch.py robots <origin> --paths "/shop?color=red"`.

All free.

## Steps

1. Crawl and run `arch.py`. State how many pages the crawl covered against the sitemap; depth is understated for pages whose parents were not crawled.
2. **Depth.** Read `depth_histogram` and `deeper_than_limit`. Three clicks is a convention for important pages, not a Google rule; Google states only that pages should be reachable by crawlable links. Money pages deeper than 3, and pages in `unreachable_from_home`, are the findings.
3. **Tree.** Read `tree_counts`. A good tree has a small number of top-level sections that match what people search for, each with a hub page (category or guide) that links to its children and that its children link back to. Check each large prefix has a page at that path; a prefix with 40 children and no hub page is a finding.
4. **URLs.** Check `hygiene`. Google recommends readable words, hyphens between words, one consistent case and no parameters that do not change content ([URL structure](https://developers.google.com/search/docs/crawling-indexing/url-structure)). Report `uppercase_in_path`, `underscore_in_path` and non-ASCII paths as `low`; do not propose renaming indexed URLs without a redirect map. Do not set a length rule; the 100-character list is a convention.
5. **Parameter and facet traps.** If `parameter_urls_share` is high or `parameter_keys` show filter or sort keys (color, size, sort, page, sessionid), fetch five examples with `seo_fetch.py page`. Check their canonical and robots meta. Google's options are: block filter URLs in robots.txt, return 404 for empty or nonsensical combinations, use `rel="canonical"` to the unfiltered page (less reliable long term), and `nofollow` on every link to them ([faceted navigation](https://developers.google.com/search/docs/crawling-indexing/crawling-managing-faceted-navigation)). Pick one per case and state the trade-off. Before blocking, check the filter does not produce a page people search for (for example "red running shoes"); such pages deserve a clean, indexable URL.
6. **Breadcrumbs.** `breadcrumb_schema_share` below 1 on pages deeper than the home page is a `medium` finding if visible breadcrumbs exist, or a design suggestion if they do not. Breadcrumbs should follow a typical user path, not only the URL ([docs](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb)).
7. **Proposed structure.** Draw the target as a tree with the URL for each node, labeled `keep`, `new`, `merge` or `redirect`. Start from the topics and money pages, not from the current folders. Each node says which query family it serves and what links to it. Keep the tree to what the site has content for; a hub with no children is not proposed.
8. **Migration list.** For each `merge` or `redirect`, give old URL, new URL and the 301 rule. Mark the tree `proposal, needs owner approval`; moving URLs risks traffic and is a decision for the owner.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Site architecture: <site>, <date>`. After **Findings**, add two sections: **Current structure** (depth histogram and the tree with page counts, from `arch.py`) and **Proposed structure** (fenced tree, then the redirect table). Save to `.seo/reports/site-architecture-<YYYY-MM-DD>.md`.

## Checks before reporting

- All counts in the report come from `arch.py` output of this run, with the crawl size stated.
- Every parameter-trap finding names at least five real example URLs fetched, with their status and canonical.
- A URL proposed for blocking was checked against the sitemap and against Search Console data if available, so indexed, traffic-earning pages are not cut.
- Every redirect in the proposal has an existing destination that returns 200.
- The report states the crawl date, the page limit used and how many sitemap URLs were not crawled.

## Do not

- Do not describe three clicks or a URL length as a Google rule.
- Do not block parameter URLs in robots.txt and also rely on `noindex` or canonical on them; a blocked URL cannot be crawled to read either.
- Do not propose renaming the whole URL scheme for hygiene reasons alone.
- Do not invent categories the site has no content for.
- Do not treat a capped crawl as the whole site.
- Do not move URLs without a redirect map the owner has approved.
