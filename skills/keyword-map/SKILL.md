---
name: keyword-map
description: Groups a keyword list into clusters by the search results they share, maps each cluster to the page that should rank for it, and finds clusters with two competing pages (cannibalization) and clusters with no page. Use when the user asks which page targets which keyword, wants a keyword map or content plan, asks why two pages compete, or has a keyword list and needs to know what to create.
license: MIT
metadata:
  version: "1.0"
---

# Keyword map

Assigns every keyword to a cluster and every cluster to one page, so each topic has exactly one page aiming at it. The owner gets a map with three lists: topics that are covered, topics where two pages compete, and topics that need a new page.

## Inputs

- A keyword list. Normally `.seo/keywords/<topic>-<date>.csv` from `keyword-research`; any CSV with a `keyword` column works. Optional columns: `volume`, `intent`, `serp_urls`.
- The site URL, from the user or `.seo/context.md`.
- A Search Console CSV with `query`, `page`, `impressions` columns, if the owner has one. Optional; it turns suspected cannibalization into confirmed.

## Data

- Page inventory: `python3 scripts/seo_fetch.py sitemap <origin>/sitemap.xml`, then titles: `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/<host>-<YYYY-MM-DD>.jsonl --limit 300`. Write `pages.csv` with columns `url,title` from the JSONL, using `final_url` as `url`. Free.
- SERP URLs per keyword, for the strongest clustering: search the keyword with the agent's web search and record the top 10 result URLs in the `serp_urls` column, separated by `|`. A sample from one location; free, slow, so do it for the top keywords only (up to about 50).
- Paid, optional: DataForSEO, SERP API, Google organic live, for the top 10 URLs of many keywords at once. Check the current price at dataforseo.com, state the estimated cost for the keyword count, read `Paid data budget` in `.seo/context.md`, call only within it, and report the spend.

## Steps

1. Build `pages.csv` from the sitemap and crawl. Pages that returned a non-200 status, or whose canonical points elsewhere, are left out and listed under **Not checked**.
2. Fill `serp_urls` for as many keywords as the budget of time or money allows. Keywords without it are clustered by shared words.
3. Run `python3 scripts/cluster.py <keywords.csv> --pages pages.csv [--gsc gsc.csv] --out .seo/keywords/map-<YYYY-MM-DD>.csv`.
4. How it clusters (this is the documented method, state it in the report):
   - Keywords are sorted by volume (known first), then shortest. Each keyword joins the best-matching existing cluster head or starts a new cluster.
   - With `serp_urls` on both: they join when they share at least 3 of the top results (`--min-overlap`). Three is a convention, not a rule from Google.
   - Without: they join when the stemmed content words of the two keywords have Jaccard similarity of at least 0.5 (`--min-jaccard`). This groups word variants; it cannot see that "sneakers" and "trainers" mean the same.
   - Each cluster reports `cluster_method` (`serp`, `terms`, `serp+terms`, `single`), so the owner can see how much rests on SERP evidence.
5. How it maps pages: a page matches a cluster when at least 75% of the head keyword's stemmed words appear in its title, H1 and URL slug. With Search Console data, pages that received impressions for the cluster's queries also count.
6. Statuses:
   - `covered`: one page.
   - `cannibalized`: needs Search Console data; two or more pages each hold at least 20% of the cluster's impressions and at least 10 impressions.
   - `possible-cannibalization`: two pages match by title only. Not confirmed; the report says what would confirm it.
   - `no-page`: inventory exists and nothing matches.
   - `unknown`: no inventory was given.
7. Read the summary JSON. Open each `cannibalized` cluster's pages with `python3 scripts/seo_fetch.py page <url>` and decide which page is the primary (the one with the intent match, the more links, or the one that already ranks better). The others are merged, redirected, or re-pointed to a different cluster; give one action per page.
8. For each `no-page` cluster, set the page type from the cluster intent (informational: guide; commercial: comparison or list; transactional: product, category or landing page) and keep the `suggested_slug` or propose a better one. Sort by cluster evidence: more keywords, known volume, SERP-based clustering, Search Console impressions. If volume is unknown, say so.
9. Pages in `pages_without_cluster` are listed as information. A page without a keyword cluster is not a problem by itself; do not recommend deleting it.

## Output

The CSV at `.seo/keywords/map-<YYYY-MM-DD>.csv` and a report in the shape of [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Keyword map: <site>, <date>`:

- **Do first:** up to 5 actions: resolve the most-impression cannibalization, then create the best-evidenced missing page.
- **Findings:** one finding per cannibalized cluster (pages, impressions split, primary page, action per other page) and one table of pages to create (cluster head, intent, page type, slug, evidence).
- **Not checked:** keywords without SERP data, pages not fetched, no Search Console file.
- **Data used:** thresholds used, method per cluster, dates, any paid spend.

Save it to `.seo/reports/keyword-map-<YYYY-MM-DD>.md`.

## Checks before reporting

- The counts in the report come from the script summary.
- Every `cannibalized` status has Search Console numbers behind it; title-only matches are labeled `possible`.
- Each `no-page` cluster was checked against the sitemap by hand for a page with a different title that covers it (a rename is not a missing page).
- Two pages are called competing only after checking that they target the same intent; a guide and a product page for one phrase can both be right.
- Clusters built from words only are labeled as such.

## Do not

- Do not merge or redirect pages on `possible-cannibalization` alone.
- Do not assign two clusters to one page unless the owner asks for it, and do not split a cluster across pages.
- Do not invent volume to rank clusters.
- Do not map keywords to pages that are noindexed or redirected.
