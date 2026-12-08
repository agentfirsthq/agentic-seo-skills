---
name: content-brief
description: Builds a content brief for one target query from the live search results: the search intent, what the top pages cover, the questions people ask, the entities and terms to include, the gaps, a recommended outline, a title, and internal links to add. Use when the user asks for a content brief, an outline for a post or page, what to cover to rank for a query, or what the top results have that the site's page lacks.
license: MIT
metadata:
  version: "1.0"
---

# Content brief

Reads the pages that currently answer a query and turns them into a brief a writer can follow: what the searcher wants, what every good result covers, what none of them covers, and the outline to write. The owner gets one brief per query, with the evidence behind each recommendation.

## Inputs

- The target query, and the country and language. Ask once if missing.
- The site, from the user or `.seo/context.md`: audience, product, voice, competitors.
- Optional: an existing page for the same query (then use `content-refresh` instead), and the keyword row from `.seo/keywords/` with its intent.

## Data

- The agent's web search for the target query. Record the top 10 organic results in order, and note the People Also Ask questions, related searches and any SERP features shown (video, forum threads, product grids, AI answer). A sample from one location, not a ranking measurement.
- Each result page: `python3 scripts/seo_fetch.py page <url> --text > .seo/crawl/serp-<slug>-<YYYY-MM-DD>/<position>.json`. Free.
- The site's pages for internal links: `python3 scripts/seo_fetch.py sitemap <origin>/sitemap.xml`.
- Paid, optional: DataForSEO, SERP API, Google organic live, for the result list and People Also Ask in one call. Check the current price at dataforseo.com, state the estimated cost, read `Paid data budget` in `.seo/context.md`, call only within it, and report the spend. Keywords Data, search volume, only if the owner wants volume for the query; otherwise write "volume unknown".

## Steps

1. Run the search and save the top 10 results. Skip results you cannot use (video-only, PDFs, login walls, the owner's own site) and take the next, so that 5 to 10 pages are fetched. Fewer than 5 usable pages: report it and stop.
2. Create the folder, then fetch each page into it. Pages with `empty_shell_suspect: true` have no text in raw HTML; render them in the agent's headless browser or list them under **Not checked**.
3. Run `python3 scripts/serp_terms.py .seo/crawl/serp-<slug>-<YYYY-MM-DD>`. It returns headings shared by at least half the pages, headings found on one page only, shared terms and phrases, questions, and word counts.
4. **Intent.** From the result types, not from the keyword: if most results are guides, the intent is informational; product or category pages, transactional; lists and comparisons, commercial. Mixed results mean the page can win only one of them; pick it and say which. Name the page format that matches (guide, list, comparison, tool, category page).
5. **What the top pages cover.** From `common_headings`: topics at least half of the pages have. These are the minimum a page needs to be a plausible answer. List them with the count ("7 of 9").
6. **Questions.** Merge People Also Ask, the question headings from the script, and Search Console queries if the owner provided them. Keep those that fit the intent. Each question becomes a heading or a sentence in an answer.
7. **Entities and terms.** From `common_terms`, keep the names of things (products, standards, people, places, tools, units) and the concepts a knowledgeable writer would mention. Drop generic phrases. Do not ask for a number of repetitions.
8. **Gaps.** From `single_page_headings` and your read of the pages: what the results say that only one page says, what they all skip, what is out of date (check dates and versions on the pages), and what only the owner can add (first-hand data, screenshots, a worked example, a price list). The gap is the reason this page deserves to exist; if you cannot name one, say so in the brief.
9. **Outline.** One H1, then H2s in the order a reader needs them: the direct answer first, the shared topics next, the gaps after. Write each H2 as the question or phrase a searcher uses. Under each, one line on what it must contain and which source or owner fact backs it.
10. **Title and meta.** One title with the main query near the front, and one meta description that states what the reader gets. Google truncates by pixel width: about 600 px for a title on desktop (roughly 50 to 60 characters) and about 920 px for a description (roughly 120 to 155 characters); a guide, not a rule. Give one title and say why in one line.
11. **Internal links.** From the sitemap, pick 3 to 8 existing pages the new page should link to and 3 to 8 that should link to it. For each: the URL, the anchor text, and the sentence or section where it fits.
12. **Length.** Word counts of the results are context only. Give a range for the format ("most results run 1,200 to 2,400 words") and say the page should be as long as its answer needs; do not set a target.

## Output

A brief in the artifact-first shape from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Content brief: <query>, <date>`, with sections: Query and intent, Page format, Title and meta, Outline (H1, H2s with notes), Questions to answer, Entities and terms, Gaps and owner-only facts, Internal links, Sources (the fetched URLs with dates), **Not checked**, **Data used**. Save it to `.seo/reports/content-brief-<slug>-<YYYY-MM-DD>.md`.

## Checks before reporting

- Each recommended H2 is backed either by the shared-heading count, a question source, or a named gap.
- Every URL in Sources was fetched with status 200 and its date is recorded.
- The intent was set from the results, and a page of that format exists among them.
- Internal link targets return 200 and are indexable; fetch each with `seo_fetch.py page`.
- The brief makes no claim about facts (prices, dates, specs) that the writer cannot verify; those are listed as "verify at source" with the URL.

## Do not

- Do not copy competitors' headings, sentences or structure wholesale; the brief lists shared topics, and the writer covers them in the owner's own words. Scaled or copied content falls under Google's [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).
- Do not set a word count, heading count or keyword frequency as a rule.
- Do not call a term "required" because the top pages use it; say "common".
- Do not present the search sample as the ranking for every user.
