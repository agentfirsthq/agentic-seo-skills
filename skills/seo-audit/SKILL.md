---
name: seo-audit
description: Runs a whole-site technical SEO audit. Checks context, robots.txt and sitemaps, crawls a sample to a JSONL file, counts issues per template with code, measures speed on the top templates, summarizes AI crawler access, verifies the findings and returns a ranked Do first list and the focused skills to run next. Use when the user asks to audit a site, run an SEO audit, "check my whole site", find what is wrong with the site's SEO, or wants a starting point for a new site.
license: MIT
metadata:
  version: "1.0"
---

# SEO audit

Orchestrates a site-wide audit from what a crawler sees. It crawls a bounded sample, groups problems by template so one fix covers many URLs, checks speed on the biggest templates, and passes the result through `verify-findings` before it reports. The owner gets at most five changes to make first and the names of the focused skills for the rest.

## Inputs

- The site URL, or `.seo/context.md`. If the context file is missing, ask for the site URL, main audience and money pages, and suggest running `site-context`.
- A crawl limit. Default 200 pages, 1 second between requests. Larger limits need the owner's yes.
- Search Console export (CSV of pages with clicks), if the owner has one. It ranks templates by traffic. Without it, rank by money pages and sitemap size and say so.

## Data

- `python3 scripts/seo_fetch.py robots <origin> --paths / /<money-page-paths>`
- `python3 scripts/seo_fetch.py sitemap <sitemap-url>`
- `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/<host>-<YYYY-MM-DD>.jsonl --limit 200 --delay 1`
- `python3 scripts/aggregate.py <crawl.jsonl>` counts issues per template.
- PageSpeed Insights and CrUX, as in the `page-speed` skill.

All free. `crawl` prints `N/total` to stderr and resumes: run the same command again with the same `--out` after an interruption and finished URLs are skipped.

## Steps

1. Read `.seo/context.md`. Note money pages, languages, stack and `Rules`. Do not edit site files in this skill.
2. Run `robots` on the origin. Record: status, `Sitemap:` lines, whether Googlebot and Bingbot may fetch `/` and each money page. A block on `/` or a money page is `critical`; confirm it with `page <url> --ua googlebot` before reporting.
3. Run `sitemap`. Record `url_count`, `errors`, `duplicates_dropped`. If no sitemap exists, the crawl starts from the home page and reaches only pages linked within one hop of it; say so under **Not checked**.
4. Crawl. Run it in the background and report `N/total` while it runs. If the sitemap is an index with one child per template, crawl each child separately with `--limit 50` and its own `--out` file; otherwise the sample is the first pages in sitemap order and may be one template. Pass every file to `aggregate.py`.
5. Count, never eyeball. For a quick status split: `jq -r '.status' .seo/crawl/<file>.jsonl | sort | uniq -c`. For every issue per template run `python3 scripts/aggregate.py .seo/crawl/<file>.jsonl`. Copy its numbers into the report with the file name.
6. Turn each count into a finding. Group by issue and template, not by URL; list at most 10 example URLs and the full list in `.seo/reports/`. Fetch 3 examples with `page <url>` to confirm each pattern before it becomes a finding. Severities follow [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md).
7. Treat `noindex`, `canonical differs from URL` and `redirected` as questions first: they are findings only on pages the owner wants in search (check `context.md`).
8. If `empty_shell_suspect` is above 0 on any template, name it and recommend the `rendering` skill. Do not call the site client-rendered from this flag alone.
9. Speed: pick the 3 largest templates plus the home page. Run the `page-speed` steps on one representative URL each, field data first. Report only templates where field p75 fails a threshold, or say field data was not available.
10. AI crawler summary: from the `robots` output, list which AI agents may fetch `/`, which are blocked, whether `llms.txt` returned 200 and any `Content-Signal` lines. State it as access status. Whether to allow them is the owner's decision; do not recommend either way.
11. Run `verify-findings` on the draft report. Keep only its cleaned findings.
12. Rank **Do first** by traffic impact: (a) anything blocking crawling or indexing of money pages, (b) issues on the template with the most traffic or the most URLs, (c) speed failures on money templates, (d) hygiene. At most 5.
13. Map remaining findings to follow-up skills: `crawl-index` (status codes, redirects, canonicals, orphans), `robots-sitemap`, `rendering`, `page-speed`, `hreflang`, `page-audit` for single pages, `site-migration` and `pre-launch` for those events.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `SEO audit: <host>, <date>`, with these extra sections after **Findings**:

- **Coverage:** pages crawled of pages in sitemap, templates sampled, crawl file path, whether the sample is partial.
- **AI crawler access:** table of agent, may fetch `/` (yes, no), and the `llms.txt` status.
- **Run next:** the follow-up skills, each with the finding it would resolve.

Save to `.seo/reports/seo-audit-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every number comes from `aggregate.py`, `jq`, or a tool field; none from reading rows.
- Coverage is stated; a 200-page sample is never described as "the site".
- Each pattern finding was confirmed on 3 fetched examples.
- `verify-findings` ran, and the report shows its counts (in, kept, dropped).
- Speed findings cite field data; lab-only results are marked `needs check`.
- Pages that failed to fetch are under **Not checked**.

## Do not

- Do not crawl above the agreed limit or below a 1 second delay.
- Do not report per-URL lists as separate findings; report the pattern.
- Do not treat missing Search Console data as zero traffic; rank by money pages and say that.
- Do not judge indexability from the crawl row alone: it has no `x-robots-tag` header. Fetch the page for any `critical` claim.
- Do not recommend allowing or blocking AI crawlers.
