---
name: comparison-pages
description: Plans and writes honest "X vs Y" and "alternatives to X" pages. Builds a fact sheet from each competitor's own site with fetch dates, renders a sourced comparison table, states who each option suits best, and adds schema and legal care for trademark use. Use when the user asks for a vs page, an alternatives page, a comparison or versus article, or wants to compare the product with competitors without false claims.
license: MIT
metadata:
  version: "1.0"
---

# Comparison pages

Produces a comparison page whose every factual cell can be traced to a competitor's own page, fetched on a recorded date. The owner gets the draft, the fact sheet behind it, and a short list of claims that need a person to check before publishing.

## Inputs

- The page type: `X vs Y` (two products) or `alternatives to X` (a list), the own product, and the competitors. From the user or `.seo/context.md` (Competitors, Money pages).
- The own product's facts: features, pricing, limits, who it is for. Ask the owner; do not take them from memory or from a competitor's description of the product.
- The target query and its results, from the agent's web search: which format and which attributes the top results compare.

## Data

- Each competitor's own pages: pricing, features, docs, terms, changelog. `python3 scripts/seo_fetch.py page <url> --text`. Free. Use raw HTML text; if `empty_shell_suspect` is `true`, render the page in a browser and say so.
- The agent's web search for the query and for recent news about each competitor, to catch renamed plans or discontinued features.
- No paid data is needed. DataForSEO SERP API (Google organic live) is optional for the top results; check the current price at dataforseo.com, state the cost, read `Paid data budget` in `.seo/context.md`, and report the spend.

## Steps

1. Choose the attributes the reader decides on: price, free plan, key features, limits, integrations, support, data location, contract terms. Take them from what the top results compare and what the owner's customers ask. 6 to 12 attributes.
2. Fetch each competitor's pages for those attributes. Write every fact to `facts.csv` with columns `product,attribute,value,source_url,fetched`. `fetched` is today's date in `YYYY-MM-DD`. The source must be the product's own site (pricing page, docs, terms); not a review, forum or the owner's memory. If the page does not state a value, leave `value` empty: it renders as "Not published as of <date>".
3. Run `python3 scripts/facts_check.py facts.csv --domains "Own=own.com,Rival=rival.com|rival.io" --table .seo/reports/comparison-table-<slug>-<YYYY-MM-DD>.md`. Fix every error (missing source, source off the product's own site, bad date). Warnings about facts older than 90 days (a convention) mean refetch before publishing.
4. Page structure:
   - H1 with both names and the year only if the page is updated yearly.
   - A summary under the H1: who each product suits, in two sentences, including one real strength of the competitor.
   - The comparison table from step 3, with the footnotes kept as visible sources.
   - One section per attribute group (pricing, features, limits) that explains what the numbers mean for a buyer.
   - "Choose X if ..." and "Choose Y if ..." lists, each with 3 to 5 conditions that are verifiable.
   - A short section on how the comparison was made, with the date of the last check and a contact for corrections.
   - For `alternatives to X`: 5 to 10 options including the own product, each with the same attributes and a "best for" line; the own product is labeled as the page owner's product.
5. Say where the own product is weaker. A page with no weakness is not credible and invites a correction request. Use facts, not adjectives: "no free plan" not "limited".
6. Wording: "Rival lists X on its pricing page (checked 2026-12-08)". Not "Rival is expensive", "Rival can't", "the best". Opinions are labeled as opinions and tied to a stated criterion.
7. Trademarks: use the competitor's name only to identify it (nominative use), in plain text, not in a logo, not styled as part of the own brand, no suggestion of endorsement. Do not copy the competitor's logos, screenshots with their branding, or marketing text. Add a line: "Names are trademarks of their owners; this page is not affiliated with or endorsed by them." This is a practical precaution, not legal advice; the owner's counsel decides for the owner's jurisdiction.
8. Schema: `WebPage` with `dateModified` set to the last real fact check; `Product` for the own product only if its facts are on the page. Do not mark competitors' ratings or reviews up as the own product's. See [Google's structured data docs](https://developers.google.com/search/docs/appearance/structured-data/search-gallery).
9. Title, meta description, internal links to the own pricing and feature pages, and links to each competitor fact source.

## Output

The artifact first, as in [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md): head block (title, meta, canonical, JSON-LD), the page draft in markdown with the table, the fact sheet (`facts.csv` content with dates), **Claims to verify** (every opinion line and every fact that needed a rendered page), **Not checked**, **Data used**. Save to `.seo/reports/comparison-pages-<slug>-<YYYY-MM-DD>.md`.

## Checks before reporting

- `facts_check.py` exits 0 and the table was generated from its output, not retyped.
- Each source URL was fetched, returned 200, and still shows the value.
- The page contains at least one competitor strength and one own weakness.
- No sentence compares with a competitor without a fetched fact or an opinion label.
- A person from the owner's side has read the legal line and the wording about competitors before publication.

## Do not

- Do not take competitor facts from review sites, forums, outdated blog posts or the model's memory.
- Do not state a competitor's price or limit as current without a fetch date.
- Do not use the competitor's trademark in the page's meta keywords, hidden text, or as a way to appear as their official page.
- Do not generate pages for dozens of competitor pairs from one template; that falls under Google's [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content) unless every page has verified, different facts. Use `programmatic-pages` for that case.
- Do not publish without the owner's approval of the wording about competitors.
