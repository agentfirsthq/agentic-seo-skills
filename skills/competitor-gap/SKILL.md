---
name: competitor-gap
description: Finds topics and page types that competitors publish and the site does not. Reads competitors' sitemaps, builds a URL and title inventory, groups it into topics with a script, compares with the site's own pages, and ranks gaps by how many competitors cover each topic. Use when the user asks what competitors have that we lack, for a content gap analysis, which topics or page types to add, or how the site compares with named competitors.
license: MIT
metadata:
  version: "1.0"
---

# Competitor gap

Compares the site's page inventory with the inventories of its competitors and lists the topics and page types where the site is missing or thin. The owner gets a ranked gap list with the competitor URLs behind each entry.

## Inputs

- The own site URL and 2 to 5 competitor domains, from the user or `.seo/context.md` (Competitors). Competitors in search are the sites that rank for the owner's queries, which may differ from business competitors: if the owner is unsure, search 3 to 5 of the main queries and note which domains repeat.
- Optional: a ranked-keywords CSV for competitors (`domain,keyword,position,volume`).

## Data

- Sitemaps: `python3 scripts/seo_fetch.py robots <origin>` to find the sitemap line, then `python3 scripts/seo_fetch.py sitemap <sitemap-url> --limit 5000` for each domain and the own site. Free.
- Titles: sitemaps carry no titles. For topic quality, crawl a sample: `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/<host>-<YYYY-MM-DD>.jsonl --limit 300 --delay 1`. Without titles, the script groups by URL slug only; say so in the report.
- Paid, optional: DataForSEO Labs, ranked keywords for a domain, to show which queries the competitor's pages rank for. Check the current price at dataforseo.com, state the estimated cost per domain, read `Paid data budget` in `.seo/context.md`, call only within it, and report the spend. Write the result to `ranked.csv` with `domain,keyword,position,volume`; leave `volume` empty where the data has none.

## Steps

1. Fetch every sitemap. A domain with no sitemap, a 4xx, or an index that lists no page URLs goes under **Not checked**; do not guess its pages. Respect `robots.txt` and keep the crawl delay at 1 second or more.
2. Build `inventory.csv` with columns `domain,url,title`. Include the own site. Drop URLs that are clearly not content: tag, author, pagination, search and parameter URLs. Record how many URLs you dropped per domain.
3. Run `python3 scripts/topics.py inventory.csv --own <own-domain> [--ranked ranked.csv] --out .seo/keywords/competitor-gap-<YYYY-MM-DD>.csv`.
4. How the script works (state this in the report): each page is reduced to content words from its title and last URL segment, minus brand names and generic words (guide, best, top, blog). Terms and two-word phrases are ranked by how many domains use them, then how many pages. The top term claims its pages first, the next term claims the rest, until fewer than 2 pages remain. English stemming only.
5. Statuses per topic:
   - `gap`: no own page, at least 2 competitor domains have one.
   - `single-competitor`: no own page, only 1 competitor has it. Weak evidence; list but do not lead with it.
   - `thin`: the own site has pages, but at most a third of the competitors' average page count (when that average is 3 or more).
   - `covered`: the own site has a comparable page count. Not reported as a gap.
6. Page types: from the summary `page_types`. The first path segment is the type (`/vs/`, `/templates/`, `/glossary/`). A type is `missing` when at least one competitor has 5 or more pages in it and the site has none. This catches formats (comparison pages, templates, glossaries, tools) that topic grouping hides.
7. Check the top 15 gaps by hand. Open 2 or 3 competitor URLs per gap with `python3 scripts/seo_fetch.py page <url>` and confirm: the page is real content, on topic, status 200, indexable. Then search the own site (the sitemap, the agent's search with `site:`) to confirm the topic is really absent; a page under a different title is `covered`.
8. Judge relevance. A gap is useful only if it fits the audience and the money pages in `.seo/context.md`. Mark the rest `off-strategy` and leave them out of **Do first**.
9. Rank by evidence: number of competitor domains covering it, number of pages, ranked keywords if available (volume only where the data gave it; otherwise "volume unknown"), and fit with the money pages. For each of the top gaps give the page type and 2 or 3 competitor URLs as proof.

## Output

The CSV at `.seo/keywords/competitor-gap-<YYYY-MM-DD>.csv` and a report in [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md) shape, titled `Competitor gap: <site>, <date>`:

- **Do first:** up to 5 topics or page types to add, each with the competitor URLs that prove it.
- **Findings:** gap table (topic, status, competitor domains, competitor pages, own pages, evidence URLs), then missing page types.
- **Not checked:** domains without sitemaps, URLs dropped, titles missing, ranked data not used.
- **Data used:** sitemaps and dates, URL counts per domain, spend if any.

Save it to `.seo/reports/competitor-gap-<YYYY-MM-DD>.md`.

## Checks before reporting

- Counts per domain and per status come from the script summary.
- Each gap in **Do first** has at least 2 competitor URLs that were fetched with status 200.
- The own site was checked for the topic under other names.
- A sitemap lists what a site wants indexed, not what ranks; the report does not claim a competitor page performs well unless ranked data shows it.
- Sitemaps that were truncated at the limit are stated.

## Do not

- Do not copy a competitor's page structure or text; the gap list says what to cover, not what to reproduce. See Google's [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).
- Do not treat a topic as valuable because a competitor has many pages about it; check fit with the owner's audience.
- Do not use competitor traffic estimates from memory or guess volume.
- Do not crawl faster than 1 request per second or ignore robots.txt.
