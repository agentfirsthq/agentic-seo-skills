---
name: pre-launch
description: Runs a pass or fail checklist before a site or page goes live and right after launch: staging noindex removed, robots.txt not blocking, canonicals on the production host, titles and descriptions, sitemap, analytics, a real 404 page, HTTPS and redirects, speed basics and the AI crawler access decision, with evidence for each row. Use when the user asks for a pre-launch or go-live SEO check, is about to launch a site, relaunch or new page, or asks what to verify before removing noindex.
license: MIT
metadata:
  version: "1.0"
---

# Pre-launch

Checks the things that most often break indexing on launch day, each with a fetched result. The owner gets a pass or fail table with evidence and the launch blockers named first.

## Inputs

- The production URL (origin) and, if different, the staging URL.
- Whether the site is live yet. Before DNS or deploy, only staging can be fetched: checks that need the production host are `not checked`, and the skill must be run again within minutes of launch.
- 3 to 5 key pages (home, main money pages, one of each template).
- The analytics snippet or script host the owner uses (ask; do not guess).
- The owner's decision on AI crawlers: allow, block or undecided. Ask; record it in the report.
- `.seo/context.md` for money pages and `Rules`.

## Data

- `python3 scripts/seo_fetch.py page <url>` and `... page <url> --ua googlebot`
- `python3 scripts/seo_fetch.py robots <origin> --paths / <key paths>`
- `python3 scripts/seo_fetch.py sitemap <origin>/sitemap.xml`
- `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/pre-launch-<host>-<YYYY-MM-DD>.jsonl --limit 50 --delay 1`
- `curl -sL <url>` for raw HTML greps.

All free.

## Steps

Record each result as `pass`, `fail` or `not checked`, with the command and the value found. No other result values exist: where evidence is indirect, the finding carries confidence `needs check` ([report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md)).

1. **Noindex gone.** On each key page read `meta_robots`, `meta_googlebot` and `headers["x-robots-tag"]`. Any `noindex` on production is a `critical` fail. On staging, `noindex` is expected; confirm the production build does not carry the staging flag (config or environment variable) and re-run after launch.
2. **Robots.txt.** `status` 200 (or 404, which allows everything). `robots` shows Googlebot and Bingbot allowed for `/` and every key path. `Disallow: /` is a `critical` fail. A `Sitemap:` line with an absolute production URL is a pass. Rules: [Google robots.txt docs](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt).
3. **Production host everywhere.** For each key page, `canonical` must be a single absolute URL on the production host. Search the raw HTML and the sitemap for the staging host: `curl -sL <url> | grep -o '<staging-host>' | sort | uniq -c`. Any hit in canonical, `hreflang`, `og:url`, JSON-LD or sitemap is a `high` fail.
4. **Titles and descriptions.** On the 50-page crawl: `jq -r '.title' <file> | sort | uniq -d` for duplicate titles; `jq -r 'select(.title == null) | .final_url' <file>` for missing; same for `meta_description`. Missing title on a key page is a `high` fail; missing description is `low`. Titles are a convention-level check; duplicate titles are `high` on traffic-carrying templates or money pages and `medium` elsewhere.
5. **Sitemap.** `sitemap` returns 200, with URLs on the production host. In the crawl, each listed URL returns 200 and is not `noindex` (`jq -r 'select(.status != 200) | .requested_url' <file>`). Submission in Search Console and Bing Webmaster Tools is the owner's step: mark `not checked` until the owner confirms the property is verified and the sitemap is submitted.
6. **Analytics.** `curl -sL <url> | grep -c '<snippet-or-host>'` on each key page. Found in raw HTML is a pass. Not found in raw HTML is `not checked`, with a finding of confidence `needs check`: the tag may load through a tag manager or after consent, so confirm in a rendered page. Not found there either is a `high` fail for a business site.
7. **404 page.** Fetch `<origin>/seo-check-<random hex>` with `page`. It must return 404 or 410. A 200 is a soft 404 and a `high` fail; a redirect to the home page is also a fail ([Google HTTP status docs](https://developers.google.com/search/docs/crawling-indexing/http-network-errors)). The page should link to useful destinations.
8. **HTTPS and redirects.** `page http://<host>/`, `page http://www.<host>/` and `page https://www.<host>/` (or the bare host, whichever is not canonical): each reaches the canonical `https://` URL in one permanent hop (301 or 308) with `redirect_chain` showing it. `error` set on the HTTPS fetch means a certificate or connection fault: `critical`. List insecure subresources: `curl -sL <url> | grep -oE '(src|href)="http://[^"]+' | sort -u`; each hit is a `medium` fail.
9. **Speed basics.** On the home page and one money page, check by raw HTML: the first image is not `loading="lazy"`, images have `width` and `height`, `viewport` is set, and `curl -sI -H 'Accept-Encoding: gzip, br' <url>` shows a `content-encoding`. New sites have no field data; for real Core Web Vitals run the `page-speed` skill after traffic arrives and report these as `not checked` for field data, with findings of confidence `needs check`, not as ranking problems.
10. **Content basics.** Per key page: `h1_count` is 1, `lang` is set, `word_count` is not zero, `empty_shell_suspect` is false (if true, run `rendering`), every `jsonld` block has `valid_json: true`.
11. **AI crawler access.** From `robots`, list each AI agent as allowed or blocked for `/`, plus `llms_txt_status` and any `Content-Signal`. Compare with the owner's decision: a mismatch is a `high` fail; `undecided` is `not checked`, with a finding that asks the owner for the decision; it is not a fail.
12. **Replacing an old site?** If URLs change, stop and run `site-migration`; a launch without a redirect map is a `critical` fail.
13. List launch blockers (`critical`, `high` fails) first in **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Pre-launch: <host>, <date>`. Put this table before the findings:

```markdown
| Check | Result | Evidence |
|---|---|---|
| Noindex removed | fail | https://example.com/ `meta_robots`: "noindex, nofollow" |
| Robots allows Googlebot | pass | `robots`: Googlebot may fetch `/`, `/pricing` |
| Sitemap submitted | not checked | owner confirmation needed |
```

Each fail then gets a finding with the exact fix. Save to `.seo/reports/pre-launch-<YYYY-MM-DD>.md`.

## Checks before reporting

- Each `pass` has a fetched value in the Evidence column; no row is `pass` from assumption.
- Staging results are labeled staging; production-only rows are `not checked` until the site is live.
- The 404 test used a path that cannot exist.
- The analytics check names the snippet searched for.

## Do not

- Do not remove `noindex` or edit site files; hand the owner the exact change.
- Do not mark Search Console steps as done.
- Do not recommend allowing or blocking AI crawlers; compare with the owner's decision.
- Do not report lab speed scores as pass or fail for rankings.
