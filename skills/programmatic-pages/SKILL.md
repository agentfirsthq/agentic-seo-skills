---
name: programmatic-pages
description: Plans pages generated at scale from a data source (cities, products, integrations, templates, comparisons). Designs the template, sets a minimum of unique data per page, decides which rows are indexed, noindexed or skipped, controls the sitemap and internal links, and reviews a sample of 5 pages before any scale-up. Use when the user asks for programmatic SEO, template pages from a database or CSV, location or integration pages at scale, or whether a set of generated pages is safe to publish.
license: MIT
metadata:
  version: "1.0"
---

# Programmatic pages

Decides whether a dataset can support one page per row and which rows qualify. A page earns a place in the index by showing something a searcher cannot get from the other pages of the set. The owner gets the template design, a per-row verdict, the sitemap and linking rules, and a reviewed sample of 5 pages before anything is generated in bulk.

Google's [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content) covers many pages generated to rank without helping users, however they are produced. This skill is built around passing that test with evidence.

## Inputs

- The data source as a CSV or a table export: one row per planned page, with a column that becomes the URL slug.
- The query pattern the pages serve ("plumber in <city>", "<tool> integration", "<a> vs <b>"). Ask for 2 or 3 example queries.
- The site's URL and existing pages from `.seo/context.md`. Where the data comes from and how fresh it is.

## Data

- The dataset and its columns, read directly. Free.
- The live results for 3 example queries, from the agent's web search: what the top pages show, and whether they are programmatic pages. Fetch 3 to 5 with `python3 scripts/seo_fetch.py page <url> --text`.
- The site's sitemap, `python3 scripts/seo_fetch.py sitemap <origin>/sitemap.xml`, to see existing pages that overlap.
- Paid data is not needed. DataForSEO Keywords Data (search volume) may size the query pattern; check the current price at dataforseo.com, state the cost, read `Paid data budget` in `.seo/context.md`, and report the spend. Without it write "volume unknown".

## Steps

1. Test the idea before the data. For each example query, read the top pages. Ask: what does a searcher want that a row of data can give? If the answer is only the keyword swapped into a paragraph, stop and report that the pattern does not support a page per row.
2. Define the unique value of a page: the fields that differ per row and that the searcher cares about (local prices, specs, availability, ratings from real sources, steps that differ by item). A paragraph of generic text with the name swapped is not unique value.
3. Run `python3 scripts/dataset_check.py <data.csv> --key <slug-column> --required <comma-separated> --out .seo/reports/programmatic-pages-<YYYY-MM-DD>.csv`. Defaults: a page needs 6 filled fields, 3 of them with values that differ between rows. These numbers are a starting point; tune them from the sample in step 8.
4. Read the output:
   - `fields_without_unique_value`: columns that are the same on almost every row. They are template text, not page value.
   - verdicts: `index` (enough unique data), `noindex` (publish for users if useful, keep out of the index and the sitemap), `skip` (do not publish: empty or duplicate slug, missing required field).
   - `index_share`: if it is low, the dataset is not ready; improve the data before building more templates.
5. Template design. Fixed: H1 built from the query pattern, a direct answer in the first paragraph built from the row's own data, the data sections, a clear next step. Variable: every unique-value field. Write each paragraph as a rule over data ("if the row has `avg_price`, show it with its source and date") and omit a section when its data is empty instead of showing a filler line.
6. Indexation control: rows with verdict `index` get `<meta name="robots" content="index,follow">` (or no tag) and a sitemap entry with an honest `lastmod`; `noindex` rows get `<meta name="robots" content="noindex,follow">` and no sitemap entry. Do not use robots.txt to block them, because Google then cannot see the noindex. Each page has a self-referencing canonical.
7. Internal linking: every indexed page is linked from a hub page (a category or index page) that lists its children in a crawlable link, and each page links to 3 to 5 related rows chosen by data (same state, same category), not at random. Hubs of more than about 100 links are paginated or split. Pages with no inbound link will not be found by a crawler.
8. Sample review before scale: take `review_sample` from the script output (weakest, median and strongest non-skipped rows plus random ones; set `--seed` to repeat it). Generate only those 5 pages, then fetch each live page (staging URL if not yet live) with `python3 scripts/seo_fetch.py page <url> --text`; if `empty_shell_suspect` is true, render it as in the `rendering` skill. Check against **Checks before reporting**. Report each of the 5 with a verdict and what to change in the template or the data.
9. Scale rule: generate a first batch of about 20 pages, or 10% of `index` rows if that is fewer (a convention), only after the owner approves the sample. Wait for Search Console to show indexing and impressions for the batch (usually weeks, not days) before the next. Report what to watch: indexed vs discovered, "Crawled, currently not indexed" and "Duplicate" statuses.

## Output

The report in the shape of [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Programmatic pages: <pattern>, <date>`: **Do first** (up to 5), **Findings** (data readiness with script numbers, template spec, indexation and sitemap rules, linking plan, the 5-page review), **Not checked**, **Data used**. Save to `.seo/reports/programmatic-pages-<YYYY-MM-DD>.md`, with the row-verdict CSV beside it as `.seo/reports/programmatic-pages-<YYYY-MM-DD>.csv`.

## Checks before reporting

- Counts (rows, verdicts, shares) come from the script output.
- Each sample page, fetched from the live or staging URL, contains data from its own row in the first screen, and no two sample pages are interchangeable if the names are swapped.
- Every claim in a generated section has a data field and a source behind it; no statistics were written by a model without a source.
- The sitemap lists only `index` rows; `noindex` and `skip` rows do not appear in it.
- The pages are useful to a visitor who never searches: they answer a question on their own.

## Do not

- Do not generate pages for rows with a verdict other than `index` just to reach a page count.
- Do not fill empty fields with text written by a model to make a page look complete.
- Do not scale from 5 pages to thousands in one step.
- Do not block thin variants in robots.txt instead of using noindex.
- Do not create near-duplicate pages for spelling or word-order variants of one query.
