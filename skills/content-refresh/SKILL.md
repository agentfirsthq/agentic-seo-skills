---
name: content-refresh
description: Updates an existing page that is losing traffic or has gone stale. Compares the current page with the current search results, finds outdated dates, prices and versions, missing questions and a weak introduction, and proposes edits as before and after blocks while keeping the URL. Use when the user asks to refresh, update or improve an old post or page, asks why an older page dropped, or wants a content update checklist.
license: MIT
metadata:
  version: "1.0"
---

# Content refresh

Checks one published page against what is true and what ranks today, and returns the exact edits to make. The owner gets a list of before and after blocks, the claims that need a human check, and a rule for when the modified date may change.

## Inputs

- The page URL. If the user gives a path, take the origin from `.seo/context.md`.
- The query the page should rank for. If the owner does not know, take the top query from Search Console data if provided, else infer from title and H1 and mark it as inferred.
- Optional: a Search Console CSV for the page (queries, clicks, impressions, position, by month) to show the decline and the queries involved.
- The owner's current facts for anything that changed (new price, new feature, new version). Ask; do not guess.

## Data

- The page: `python3 scripts/seo_fetch.py page <url> --text > .seo/crawl/content-refresh-<host>-<YYYY-MM-DD>.json`. Free.
- The current results for the query: the agent's web search, top 10, with People Also Ask questions. Fetch the 5 to 10 usable pages with the same command into `.seo/crawl/serp-<slug>-<YYYY-MM-DD>/<position>.json`, one file per result position (`1.json`, `2.json`, and so on). A sample from one location.
- Paid, optional: DataForSEO, SERP API, Google organic live, if the owner wants the results pulled in one call. Check the current price at dataforseo.com, state the cost, read `Paid data budget` in `.seo/context.md`, call only within it, and report the spend.

## Steps

1. Fetch the page. Status must be 200 and `meta_robots` must not say `noindex`; if not, stop and report that, because a refresh does not fix it. Run `python3 scripts/seo_fetch.py robots <origin> --paths <path>` to confirm the page is crawlable.
2. Fetch the results as described in Data, then run `python3 scripts/refresh_scan.py .seo/crawl/content-refresh-<host>-<YYYY-MM-DD>.json --serp .seo/crawl/serp-<slug>-<YYYY-MM-DD>`. With fewer than 3 usable results the script returns an error for the comparison; report the gap check as not done.
3. **Outdated facts.** From `signals`: years older than the current one, prices, version numbers and relative-time words ("latest", "currently", "this year"). Ignore copyright footers. For each remaining hit, open the source (the vendor's page, the documentation) and record the current value with its URL. A year in the title or H1 that is not the current year is a `high` finding if the query is a "best of year" style query.
4. **Missing questions.** From `serp.topics_not_in_page_headings`: topics at least half the results have as headings and the page does not. `mentioned_in_page_text: true` means a heading is enough; `false` means the section must be written. Add People Also Ask questions the page does not answer.
5. **Weak introduction.** Read `first_words` and the first paragraph. It is weak if it starts with background instead of the answer, does not contain the page's main query, or takes more than 3 sentences to reach the answer. Write the replacement as a direct answer of 40 to 60 words (a convention, not a Google rule).
6. **Links.** Fetch up to 20 outgoing links with `seo_fetch.py page`; list those that redirect, return 4xx or 5xx, or point at a page that is outdated. Add 3 to 5 internal links from pages that exist now.
7. **Decline check.** If Search Console data was provided, compare the last 28 days with the 28 before for the page. A drop with no outdated facts and no missing topics is not a content problem; say so and name what to check next (indexing, a competitor, seasonality) instead of editing for the sake of editing.
8. Write each edit as a block:

   ```
   ### Edit 3: Pricing section, line "Plans start at $29/month"
   Before: Plans start at $29/month.
   After: Plans start at $39/month (checked on https://example.com/pricing, 2026-12-08).
   Why: the vendor's page shows $39; source fetched today.
   ```

   Group the edits: facts, new sections, introduction, links, title and meta.
9. Title and meta description: change them only if the title has a stale year, does not match the intent the results show, or the page has high impressions and low clicks. Give one title.
10. Dates. Change `dateModified` in the JSON-LD and the visible "Updated" date only when the substance changed: facts corrected, sections added, or the answer revised. Do not change them for a typo or a restyle. `datePublished` never changes.
11. Keep the URL. Never change the slug in a refresh; if the topic changed enough to need a new URL, say so and stop.

## Output

A list of edits in the blocks above, then the report shape from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Content refresh: <url>, <date>`: **Do first** (up to 5 edits ranked by likely impact), **Findings**, **Claims to verify** (each new fact with its source URL), **Not checked**, **Data used**. Save it to `.seo/reports/content-refresh-<slug>-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every changed fact has a source URL fetched on the day of the report.
- The page's main query says whether it came from the owner, Search Console or inference.
- New sections were written from sources or owner facts, not copied from the results, and carry no filler phrases such as "it's important to note" or "in today's fast-paced world".
- The URL, canonical and indexability are unchanged by the edits.
- The modified date is proposed only with the list of real changes that justify it.

## Do not

- Do not bump the date to look fresh. Search engines and readers both see changes in content, not in timestamps.
- Do not rewrite sections that are accurate and ranking; list them as "keep".
- Do not add sections only because the competitors have them if they do not serve the intent.
- Do not invent new data, quotes or experience for the refreshed sections.
