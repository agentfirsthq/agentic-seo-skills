---
name: robots-sitemap
description: Validates robots.txt (syntax, accidental blocks of pages, CSS and JavaScript, sitemap lines, AI crawler rules) and XML sitemaps (non-200, noindex and non-canonical URLs, lastmod, size limits of 50,000 URLs and 50 MB), then writes corrected files. Use when the user asks to check or fix robots.txt or the sitemap, asks why Google cannot crawl pages, why the sitemap shows errors in Search Console, or asks to generate a robots.txt or sitemap.xml.
license: MIT
metadata:
  version: "1.0"
---

# Robots and sitemap

Reads robots.txt and every sitemap the way Google does, tests real paths against the rules with code, and finds URLs the sitemap should not list. The owner gets findings with evidence and corrected `robots.txt` and `sitemap.xml` content to apply.

## Inputs

- The site URL or `.seo/context.md` (money pages, languages, `Rules`).
- Sitemap URL, if known; otherwise the `Sitemap:` lines from robots.txt, then `/sitemap.xml`.
- The owner's wish for AI crawlers (allow, block, undecided). The skill never chooses it.

## Data

- Rules and status: `python3 scripts/seo_fetch.py robots <origin> --paths / <money paths>`.
- The file itself: `curl -sL <origin>/robots.txt -o .seo/crawl/robots-sitemap-<host>-<YYYY-MM-DD>.txt`
- Lint and path tests with Google's matching: `python3 scripts/robots_check.py <robots file> --agents Googlebot Bingbot GPTBot --paths / /blog/ <asset paths>`. `seo_fetch.py robots` uses the same matching on the live file; `robots_check.py` lints a saved or draft file and tests it before it is deployed.
- Sitemap URLs: `python3 scripts/seo_fetch.py sitemap <url> > .seo/crawl/robots-sitemap-<host>-<YYYY-MM-DD>.json`
- Sample status, noindex and canonical: `python3 scripts/seo_fetch.py crawl <sitemap-url> --out .seo/crawl/<host>-<YYYY-MM-DD>.jsonl --limit 200 --delay 1`

All free.

## Steps

1. **Status and size.** Read `status` from `robots`. Google treats any 4xx except 429 as "no robots.txt", so everything is allowed; 429 and 5xx stop crawling for the first 12 hours, then Google uses the last good copy for up to 30 days. A 5xx on robots.txt is `critical`. The file limit is 500 KiB; content past it is ignored ([Google robots.txt docs](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)).
2. **Syntax.** Run `robots_check.py`; read `issues`. Fix unknown directives, typos (`Dissallow`), rules before any `User-agent`, and relative `Sitemap:` URLs (must be absolute). Google supports only `user-agent`, `allow`, `disallow`, `sitemap`; `crawl-delay` and `noindex:` lines are ignored by Google, so remove `noindex:` and tell the owner it does nothing.
3. **Accidental blocks.** Test with `--paths`: `/`, every money page, one URL per sitemap template, and the CSS and JavaScript files the home page loads (list them with `curl -sL <origin> | grep -oE '(href|src)="[^"]+\.(css|js)[^"]*"'`). `Disallow: /` for `*`, Googlebot or Bingbot is `critical`. A blocked money page is `critical`. Blocked CSS, JavaScript or image files that the page needs is `high`: Google advises against it ([Google robots intro](https://developers.google.com/search/docs/crawling-indexing/robots/intro)).
4. **Block versus index.** `Disallow` stops crawling, not indexing; a blocked URL can still be indexed from links. A page that must stay out of search needs `noindex`, and the page must be crawlable for Google to see it. Flag any URL that is both blocked and noindex.
5. **AI crawlers.** From `robots`, list each AI agent, allowed or blocked for `/`, plus `Content-Signal` lines and the `llms_txt_status`. Report status only; compare it with the owner's stated wish and flag mismatches.
6. **Sitemap discovery.** At least one `Sitemap:` line or a sitemap submitted in Search Console. Each must return 200 and valid XML (`errors` in the `sitemap` output).
7. **Size limits.** A sitemap file holds at most 50,000 URLs and 50 MB uncompressed ([Google sitemap docs](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)). A sitemap index lists up to 50,000 sitemaps ([sitemaps.org](https://www.sitemaps.org/protocol.html)). The tool merges files, so measure each file in `sitemaps_read`:
   ```bash
   python3 - <sitemap-url-1> <sitemap-url-2> <<'EOF'
   import gzip, re, sys, urllib.request
   for s in sys.argv[1:]:
       raw = urllib.request.urlopen(urllib.request.Request(s, headers={"User-Agent": "Mozilla/5.0"})).read()
       raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
       print(s, "bytes", len(raw), "locs", len(re.findall(rb"<loc>", raw)))
   EOF
   ```
8. **URL quality.** URLs must be absolute and on the site's canonical host and protocol. From the crawl file (`<crawl>.jsonl` below, the output of the crawl command in Data) count the URLs that break the rule "list only 200, indexable, self-canonical URLs":
   ```bash
   jq -r 'select(.status != 200) | "\(.status)\t\(.requested_url)"' <crawl>.jsonl | wc -l
   jq -r 'select((.meta_robots // "") | test("noindex"; "i")) | .requested_url' <crawl>.jsonl | wc -l
   jq -r 'select(.status == 200 and (.canonical | length) > 0 and .canonical[0] != .final_url) | .requested_url' <crawl>.jsonl | wc -l
   ```
   Run each without `wc -l` for the examples. A sitemap where most URLs fail is `high`; single failures are `medium`. Header-level `noindex` is not in crawl rows; fetch money pages with `page`.
9. **lastmod.** Google uses it only when it is consistently and verifiably accurate, in W3C Datetime format; it ignores `priority` and `changefreq`. Count with code: URLs with no `lastmod`, a future date, a bad format, or one date on every URL (a sign the value is the build time). `lastmod` that is always "today" is `medium`: remove it rather than fake it.
10. **Write corrected files.** For robots.txt: keep every rule the owner wants, fix the faults, add absolute `Sitemap:` lines. For the sitemap: take the URL list from `sitemap` output, drop failing URLs, replace redirecting URLs with their `final_url` when that returns 200 and is indexable, keep `lastmod` only if accurate, split into files under the limits. Do not write to site files unless the owner asks.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Robots and sitemap: <host>, <date>`. After the findings, add **Corrected robots.txt** and **Corrected sitemap** (full file for under 50 URLs, otherwise the generation rule and the output path under `.seo/`). Save to `.seo/reports/robots-sitemap-<YYYY-MM-DD>.md`.

## Checks before reporting

- Each blocked-path claim comes from `seo_fetch.py robots` (live file) or `robots_check.py` (draft) output with the agent and path, not from reading the file.
- The robots file used was the one served today, saved with its date.
- Sitemap counts and sizes come from commands; if the crawl was a sample, say how many of the listed URLs were checked.
- The corrected files were run through `robots_check.py` and `sitemap` again and show no issues.

## Do not

- Do not use robots.txt to remove a page from search results.
- Do not decide whether to allow AI crawlers.
- Do not invent `lastmod` values.
- Do not add `noindex:` or `crawl-delay` lines to satisfy Google.
