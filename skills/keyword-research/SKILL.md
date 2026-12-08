---
name: keyword-research
description: Builds a keyword list from a seed topic using live search results, autocomplete, People Also Ask and Search Console data, labels each keyword with search intent and its source, and saves it as a CSV. Search volume appears only when a data source supplied it. Use when the user asks for keyword research, topic ideas, what people search for, or a keyword list for a new page, blog or site.
license: MIT
metadata:
  version: "1.0"
---

# Keyword research

Turns one seed topic into a deduplicated keyword list. Every keyword carries its intent and where it came from; volume is filled only from a data source and left blank otherwise. The owner gets a CSV and a short list of the keywords worth a page first, with the evidence for each.

## Inputs

- The seed topic or product, and the audience. If missing, read `.seo/context.md` (Product, Audience, Languages and regions); if that is missing too, ask for the site URL, the audience and the money pages.
- The target country and language. Results differ by market; ask once and record it.
- A Search Console export (queries CSV), if the owner has one. Optional.

## Data

Free, in this order:

1. The agent's web search for the seed and for 3 to 5 variations. Record the titles of the top results and any People Also Ask questions and related searches shown.
2. Google autocomplete for the seed: the suggestions the search box shows for `<seed>`, `<seed> for`, `<seed> vs`, and `<seed> a` to `<seed> z`. Use whatever the agent's search tool can show; do not scrape Google result pages.
3. The site's own pages: `python3 scripts/seo_fetch.py sitemap <origin>/sitemap.xml` for existing topics, so the list marks what the site already covers.
4. Search Console CSV, if provided: queries with impressions and no click are keyword candidates.

Paid, optional (DataForSEO, credentials in `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD`):

- Keywords Data, Google Ads search volume, for volume on a given list.
- DataForSEO Labs, keyword ideas and bulk keyword difficulty, for more candidates and difficulty.

Before any paid call: check the current price at dataforseo.com, state the estimated cost for this exact list size, and read `Paid data budget` in `.seo/context.md`. If it says `none` or the estimate exceeds it, do not call; ask the owner. After the call, report the spend.

## Steps

1. Write the candidates to `.seo/keywords/<topic>-candidates.csv` with columns `keyword,source,volume,volume_source`, plus `intent` only for keywords whose intent the owner already gave. Use one source label per origin: `autocomplete`, `paa`, `related`, `serp-title`, `gsc`, `site`, `dataforseo-ideas`, `owner`. Leave `volume` empty unless a tool returned it, and put the tool and date in `volume_source`.
2. Run `python3 scripts/kwlist.py .seo/keywords/<topic>-candidates.csv --out .seo/keywords/<topic>-<YYYY-MM-DD>.csv --brands <competitor and own brand names, comma separated>`. It lowercases, merges duplicates (word order ignored), joins their sources, and labels intent from query patterns.
3. Read the summary. `intent_basis` is `given` when the candidates file carried an `intent` value (the script keeps it), `pattern` when the script guessed it from query patterns, `none` when it could not. Every row with `none` or `pattern` needs a check: search the keyword, look at what the top results are (guides, product pages, category pages, comparisons) and set the intent from that. Change the CSV cell and set `intent_basis` to `serp`. Pattern labels are a first guess, not a result.
4. Intent values: `informational` (wants to learn), `commercial` (compares before buying), `transactional` (ready to act), `navigational` (looking for a specific site or brand). If the results mix two intents, pick the dominant one and put the other in `notes`.
5. Mark what the site already covers: for each keyword, compare with the sitemap URLs from Data item 3 and write `covered: <url>` or nothing in `notes`. Do not decide cannibalization here; `keyword-map` does that.
6. If the owner approved paid data, run the volume call for the final list (not the raw candidates), merge the numbers into `volume` with `volume_source`, and rerun the summary.
7. Rank by evidence, not by guess. Strong evidence: keyword appears in several sources, appears in Search Console with impressions, has a clear intent that matches a money page. Without volume, say "volume unknown" and rank by these. Pick up to 10 keywords for **Do first**.

## Output

The CSV at `.seo/keywords/<topic>-<YYYY-MM-DD>.csv` with columns `keyword,intent,intent_basis,source,volume,volume_source,notes`, then a report in the shape of [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Keyword research: <topic>, <date>`:

- **Do first:** up to 10 keywords, each with intent, the evidence that ranks it, and the page type that fits (guide, comparison, category, landing page).
- **Findings:** counts from the script summary (keywords, by intent, by source, volume known vs unknown), clusters of topics the list suggests, and keywords already covered by the site.
- **Not checked:** markets and languages not covered, sources unavailable, volume where no paid data was used.
- **Data used:** each source with date, and DataForSEO spend if any (`$0.00` if none).

Save the report to `.seo/reports/keyword-research-<YYYY-MM-DD>.md`.

## Checks before reporting

- No volume number in the CSV or report lacks a `volume_source`.
- Counts in the report match the script summary, not a recount by eye.
- Every intent label in **Do first** has `intent_basis` of `serp` or `given`.
- Search results were a live sample from one location and one session; the report says so and names the market.
- Paid spend is stated, and stays within the budget in `.seo/context.md`.

## Do not

- Do not estimate, round up or "ballpark" search volume. Write "volume unknown".
- Do not present autocomplete or People Also Ask as a measure of demand; they show that people search it, not how many.
- Do not treat keyword difficulty from one vendor as a ranking prediction.
- Do not pad the list with unrelated keywords to reach a count.
- Do not recommend a tool or vendor.
