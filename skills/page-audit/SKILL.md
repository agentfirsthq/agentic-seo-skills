---
name: page-audit
description: Audits one URL for on-page SEO from its raw HTML (status, redirects, title, meta description, robots, canonical, headings, structured data, links, images) and returns fixes with evidence. Use when the user asks to check, audit or improve a single page, asks why one page does not rank, or wants an on-page SEO review before publishing.
license: MIT
metadata:
  version: "1.0"
---

# Page audit

Checks one page the way a search crawler reads it and returns a short list of fixes, each with the evidence it was judged on. The owner gets the changes to make, in order, and a list of what could not be checked.

## Inputs

- The URL. If the user gives a path, take the origin from `.seo/context.md`.
- The page's main query, if known. Ask once; if the user does not know, infer it from the title and H1 and mark it as inferred.
- `.seo/context.md` for language, money pages and rules. Missing is fine.

## Data

- Raw HTML: `python3 scripts/seo_fetch.py page <url>`.
- The same page as Googlebot, to catch user-agent differences: `python3 scripts/seo_fetch.py page <url> --ua googlebot`.
- Rendered HTML only when `empty_shell_suspect` is `true`: open the page in the agent's headless browser and read the rendered title, headings and text.
- Robots rules for the path: `python3 scripts/seo_fetch.py robots <origin> --paths <path>`.

All free.

## Steps

1. Fetch the page with the browser user agent and with `--ua googlebot`. If status, final URL, title or canonical differ between the two, record a `high` finding with both values.
2. **Reachability.** Final status must be 200. Report every hop in `redirect_chain`; more than one hop is a `medium` finding, a loop or a 4xx/5xx end is `critical`.
3. **Indexability.** Check `meta_robots`, `meta_googlebot`, the `x-robots-tag` header and the robots rule for Googlebot. Any `noindex`, or a robots block, on a page the owner wants ranked is `critical`. Ask before calling it a bug if the page looks intentionally private (cart, account, search results).
4. **Canonical.** Exactly one canonical, absolute URL, status 200 when fetched, pointing to itself or to the page's real primary version. Fetch the canonical target to confirm its status.
5. **Title.** Present, unique to the page, contains the main query or its closest wording, reads as a reason to click. Length: Google truncates by pixel width, about 600 px on desktop (roughly 50 to 60 characters); a guide, not a rule.
6. **Meta description.** Present and specific to the page. Google often rewrites it; a missing description is `low` unless the page is a money page.
7. **Headings.** One H1 that matches the page topic. H2s should cover the questions a searcher has. Read the H1 text from the raw HTML: words joined without spaces (text split across spans) are a `medium` finding.
8. **Content.** `word_count` and the visible text: does the page answer the main query in its first screen? Thin is relative to what ranks; do not use a fixed word minimum.
9. **Structured data.** Every block in `jsonld` must be `valid_json`. Check that the types fit the page (Product on a product page, Article on a post, Organization on the home page) and that required properties for rich results exist; see [Google's structured data docs](https://developers.google.com/search/docs/appearance/structured-data/search-gallery).
10. **Links.** Internal links out (`links_internal`), descriptive anchor text, no links to redirects or 4xx (fetch up to 20 internal links to check their status).
11. **Images.** `images_missing_alt` on content images is `low`; a hero image without dimensions or with `loading="lazy"` above the fold is `medium` for speed.
12. **Language and alternates.** `lang` set and matching the content; `hreflang` entries resolve and return to this page.
13. Rank the findings by severity and by how much traffic the page gets or could get. Pick up to five for **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Page audit: <url>, <date>`. Each fix gives the exact new value: the full title, the canonical tag, the JSON-LD block. Save it to `.seo/reports/page-audit-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every finding quotes a field from `seo_fetch.py` output or the rendered page, with the URL it came from.
- A `noindex` or robots block is confirmed in the raw response, not inferred from the page being absent in search.
- Canonical and redirect targets were fetched, not assumed.
- If the page was rendered in a browser, the report says so and which fields came from the rendered version.
- Findings about the page's main query say whether the query was given by the user or inferred.

## Do not

- Do not judge head tags or JSON-LD from a markdown or reader-mode version of the page.
- Do not report keyword density or exact-match counts; they are not ranking rules.
- Do not call a page client-rendered because it uses React or Next.js; follow the raw-vs-rendered check.
- Do not propose more than one title; pick the best and say why in one line.
