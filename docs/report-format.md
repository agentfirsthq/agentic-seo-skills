# Report format

All skills that produce findings use this shape. Skills that produce an artifact (a brief, a page, a JSON-LD block) put the artifact first and keep **Not checked** at the end.

## Severity

| Severity | Meaning |
|---|---|
| `critical` | Blocks indexing, crawling or a money page right now: noindex on a key page, robots.txt blocking the site, 5xx, wrong canonical across a template |
| `high` | Costs traffic now on pages that matter: missing or duplicate titles on top pages, broken redirects, an empty shell to crawlers |
| `medium` | Limits growth: weak titles, thin internal links, missing schema on eligible pages |
| `low` | Hygiene: alt text, minor length issues, optional tags |

Severity follows impact on traffic, not how easy the fix is.

## Finding

```markdown
### [high] Title tag missing on 14 product pages

- **Where:** https://example.com/p/blue-mug (+13 more, listed below)
- **Evidence:** `seo_fetch.py page` → status 200, `"title": null`
- **Why it matters:** Google writes its own title; these pages rank 8–15 for their main query.
- **Fix:** add `<title>Blue Ceramic Mug, 350 ml | Example</title>`; template change in `product.html`.
- **Confidence:** confirmed
```

`Confidence` is `confirmed` (evidence re-checked) or `needs check` (evidence is indirect; the report says what would confirm it). Unconfirmed guesses are not findings.

## Report

```markdown
# <Skill name>: <site or URL>, <YYYY-MM-DD>

## Do first
1. <the change most likely to grow traffic, one line, links to its finding>
2. …   (at most 5)

## Findings
<findings, sorted by severity, then by traffic of the affected pages>

## Not checked
- <what was not checked and why: fetch failed, no key, out of budget, behind login>

## Data used
- <each source with date: raw HTML fetched 2026-12-08, CrUX origin data, DataForSEO SERP (cost $0.01)>
```

Save the report to `.seo/reports/<skill>-<YYYY-MM-DD>.md` when the workspace is writable ([workspace.md](workspace.md)).
