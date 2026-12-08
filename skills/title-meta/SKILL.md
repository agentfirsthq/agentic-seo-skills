---
name: title-meta
description: Writes or rewrites title tags and meta descriptions for one page or a batch (CSV in, CSV out), checks length, duplicates and query placement with a script, and returns an old/new/why table. Use when the user asks to write, fix or improve titles, title tags, meta descriptions or snippets, asks to bulk-update metadata, or asks why Google shows a different title than the one set.
license: MIT
metadata:
  version: "1.0"
---

# Title and meta description

Reads the current title and meta description of one page or many, writes replacements built from what each page actually says and the query it should win, and checks the result with a script. The owner gets a table of old value, new value and the reason, plus a CSV that can be imported.

## Inputs

- One URL, or a CSV with the columns `url`, `title`, `meta_description` and optionally `query`. If only URLs are given, fetch the rest.
- The main query per page. Order of preference: given by the user; the highest-impressions non-brand query for that page in a Search Console export; inferred from H1 and body (mark it `inferred`).
- Search Console export, if present: a Pages CSV saved as `gsc-pages.csv` (`Top pages, Clicks, Impressions, CTR, Position`) and, for queries, a Page x Query export.
- The brand name and the site language from `.seo/context.md`. Missing is fine; ask once.

## Data

- Current values: `python3 scripts/seo_fetch.py page <url>` and read `title`, `meta_description`, `headings`, `canonical`, `meta_robots`, `status`. Add `--text` when the page body is needed to write from.
- Length and duplicate checks: `python3 scripts/lint.py lint pages.csv --brand "<Brand>"`.
- Priority from a Pages export: `python3 scripts/lint.py gsc gsc-pages.csv` ranks pages by clicks lost against the median CTR of the owner's own pages at the same position.

All free.

## Steps

1. Build the working CSV. For a batch, run `page` on every URL (throttled, one at a time) and drop pages that are not status 200, are `noindex` or canonicalize elsewhere: they get no new title and go under **Not checked** with the reason.
2. Run `lint.py lint` on the current values. Keep the flags: they are the baseline and the first fixes.
3. If `gsc-pages.csv` exists, run `lint.py gsc` and start with the top of that list. Leave pages in positions 1 to 3 whose title is not flagged unchanged; a rewrite there risks a loss for an unproven gain.
4. For each page, read H1 and the first screen. The title must describe that page, not the site.
5. Write the title:
   - one unique title per page; no boilerplate shared with other pages beyond the brand;
   - the main query, or its natural wording, in the first half; a few descriptive words around it are fine, repetition is not (Google: [title links](https://developers.google.com/search/docs/appearance/title-link));
   - a reason to click when the page has one: a number, a year that is true, the format (guide, price list, tool), the audience;
   - brand at the start or end after a separator (`|`, `-`, `:`); full brand text only on the home page;
   - Google truncates by pixel width, about 600 px on desktop (roughly 50 to 60 characters). It publishes no limit, so treat this as a guide, not a rule; the script's 600 px at 20 px Arial is the same convention.
6. Write the meta description: one or two sentences saying what the reader gets, with a concrete detail from the page (a figure, a feature, a price range). Google uses it only when it describes the page better than the page text ([snippets](https://developers.google.com/search/docs/appearance/snippet)). It truncates by pixel width, about 920 px on desktop (roughly 120 to 155 characters), a guide and not a rule; the script's 920 px at 14 px is the same convention. Unique per page; a missing description on a low-value page is not worth a rewrite.
7. Do not promise what the page lacks (a free trial, a year, a price). Check every claim in the new text against the page text.
8. Run `lint.py lint` on the new CSV. Fix every flag the rewrite introduced; a remaining flag needs a stated reason.
9. Mark the language of each row if the site is multilingual and write each in its own language.

## Output

Report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Title and meta: <site or URL>, <date>`, with the table first:

```markdown
| URL | Old title | New title | Old description | New description | Why | Query (given / GSC / inferred) |
```

`Why` is one line: "old title had no query word; new puts 'blue ceramic mug' first". Under the table list pages left unchanged and why. Also write `.seo/reports/title-meta-<YYYY-MM-DD>.csv` with columns `url,new_title,new_meta_description,query,query_source` for import. Save the report to `.seo/reports/title-meta-<YYYY-MM-DD>.md`.

For a batch of more than 15 pages, write five rows first, show them and wait for the owner's go-ahead before the rest.

## Checks before reporting

- Every old value was read from the raw HTML of a 200 page, not copied from a CSV the owner pasted, unless the report says the CSV was the source.
- No two new titles are identical; `lint.py` shows no `title_duplicate` and no `title_wider_than_600px` without a reason.
- Each query source is labeled. A query taken from Search Console names the export date.
- Claims in new titles (numbers, years, "free") appear on the page.
- Brand text in the new title matches the brand name on the site's own pages.

## Do not

- Do not promise a ranking or CTR gain; changes take days to weeks to show and Google may still rewrite the title.
- Do not add keywords that do not describe the page, and do not repeat a keyword to fit it in.
- Do not use a character count as a rule; judge by pixel width and by what the title says.
- Do not change the titles of pages that are noindex, redirected or not the canonical version.
- Do not rewrite titles on many top-ranking pages at once; start with the ranked list and measure.
