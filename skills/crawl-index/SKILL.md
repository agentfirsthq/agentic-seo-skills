---
name: crawl-index
description: Finds crawl and indexing problems from a site crawl: non-200 status codes, redirect chains, canonical errors, noindex pages, duplicate titles, orphan URLs and sitemap URLs that are broken, noindexed or canonicalized elsewhere. Use when the user asks why pages are not indexed, to check redirects, canonicals or noindex across the site, to find orphan pages, duplicate titles or broken URLs, or after Search Console reports indexing errors.
license: MIT
metadata:
  version: "1.0"
---

# Crawl and index checks

Reads a crawl of the site and the sitemap, computes every count with a script, and reports the problems that stop a URL from being crawled, indexed or consolidated correctly. The owner gets findings grouped by pattern, each with a rule or redirect to change.

## Inputs

- The site URL or `.seo/context.md` (money pages and `Rules` tell which noindex or canonical is intentional).
- A crawl file `.seo/crawl/<host>-<date>.jsonl`. If none exists, create one (Data). Reuse a file from the last 7 days.
- Search Console "Pages" export (CSV of not-indexed reasons), if the owner has one. It names the URLs Google itself flagged; treat it as extra evidence, not a replacement for fetching.

## Data

- Crawl: `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/<host>-<YYYY-MM-DD>.jsonl --limit 200 --delay 1`. Resumable: rerun the same command after an interruption.
- Sitemap list: `python3 scripts/seo_fetch.py sitemap <sitemap-url> > .seo/crawl/crawl-index-<host>-<YYYY-MM-DD>.json`
- Checks: `python3 scripts/index_checks.py .seo/crawl/<host>-<date>.jsonl --sitemap .seo/crawl/crawl-index-<host>-<date>.json`
- One page in full, to confirm a finding: `python3 scripts/seo_fetch.py page <url>`; `x-robots-tag` appears only there, not in crawl rows.

All free.

## Steps

1. Run the sitemap command, then the checks script. Read `sitemap_coverage`: when `crawled` is below `listed`, results about the sitemap and orphans are partial. Say so, or rerun the crawl with a higher `--limit` the owner agreed to.
2. **Status codes** (`status_counts`, `fetch_errors`, `sitemap_non_200`). A 5xx or fetch error on a money page is `critical`; 404 on a URL the sitemap or an internal link points to is `high`. Re-fetch each before reporting; a single timeout is not a finding. Rules: [Google HTTP status docs](https://developers.google.com/search/docs/crawling-indexing/http-network-errors).
3. **Soft 404 candidates**: status 200 with a not-found title or very little text. Find them with `jq -r 'select(.status==200 and ((.title // "") | test("not found|404";"i"))) | .final_url' <crawl.jsonl>`. Fetch each; a page that says "not found" but returns 200 should return 404 or 410.
4. **Redirects** (`redirects`, `redirect_chains_over_1_hop`). Read `redirect_chain` for each hop's status. Google follows up to 10 hops (same docs); more than one hop is a convention-level `medium` finding because each hop adds latency. Permanent moves should use 301 or 308 ([Google redirects docs](https://developers.google.com/search/docs/crawling-indexing/301-redirects)); a 302 on a permanent move is `medium`. Internal links and sitemap URLs that redirect are `medium`: update them to the final URL. Fix: one rule from the old URL to the final URL.
5. **Canonicals** (`canonical_missing`, `canonical_multiple`, `canonical_to_other_url`, `canonical_target_not_clean`). Rules: [Google canonical docs](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls). Multiple conflicting canonicals are `high`. A canonical to a non-200, redirecting or noindex URL is `high`. A canonical to another URL is a finding only when the page is meant to rank on its own, such as a money page or a template where every page canonicalizes to one URL (`critical`). Missing canonical is `low`.
6. **Noindex** (`noindex_meta`). `noindex` on a page the owner wants in search is `critical`; ask about intent first for cart, account, search or thank-you pages. The crawl rows have no `x-robots-tag`: fetch money pages and up to 20 sampled URLs per template with `page` and read `headers`. A page blocked in robots.txt cannot show its noindex to Google; see `robots-sitemap`.
7. **Duplicate titles and descriptions** (`duplicate_titles`, `duplicate_meta_descriptions`). Group by template. Google has no duplicate-title penalty; the cost is pages that look alike in results. Duplicates across distinct pages that should rank for different queries are `high` on traffic-carrying templates or money pages and `medium` elsewhere. Duplicates caused by URL variants belong to the canonical finding.
8. **Sitemap hygiene** (`sitemap_non_200`, `sitemap_redirected`, `sitemap_noindex`, `sitemap_canonicalized_elsewhere`, `crawled_200_not_in_sitemap`). Google treats sitemap URLs as canonical suggestions, so the sitemap should list only 200, indexable, self-canonical URLs. Each non-conforming URL is `medium`; a sitemap where most URLs fail is `high`.
9. **Orphans** (`orphan_candidates`): sitemap URLs that no crawled page links to. Valid only when `crawled` equals `listed`; otherwise label `needs check`. Crawl rows keep at most 200 internal links per page, so pages with more links can hide inbound links. The fix names a page and an anchor for the link, and the owner decides whether the URL deserves one or should leave the sitemap.
10. Rank by money pages first, then by number of URLs affected. Pick up to five for **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Crawl and index: <host>, <date>`. Add a **Coverage** line: pages crawled, sitemap URLs listed and crawled, crawl file name. Each finding gives the pattern, the count from the script output, 3 example URLs with the fetched evidence, and the exact rule or tag change. Save to `.seo/reports/crawl-index-<YYYY-MM-DD>.md`.

## Checks before reporting

- Counts are copied from `index_checks.py` output, with the crawl file name.
- Each pattern was confirmed by fetching 3 URLs with `page`, including `x-robots-tag` for noindex claims.
- Every noindex or canonical finding states the owner's intent: confirmed bug, or asked.
- Orphan results state coverage; partial crawls are `needs check`.
- Fetch failures are under **Not checked**, not counted as 404s.

## Do not

- Do not call a URL "not indexed" from the crawl; indexing status comes from Search Console, which the crawl cannot see.
- Do not report one redirect per URL; report the rule behind them.
- Do not treat `noindex` or a canonical elsewhere as an error without checking intent.
- Do not report duplicate titles as a duplicate-content penalty.
- Do not crawl above the agreed limit or with a delay under 1 second.
