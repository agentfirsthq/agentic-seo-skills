---
name: site-migration
description: Plans and verifies a domain, URL structure, protocol or platform migration: pre-move inventory from crawl and sitemap, a 1:1 redirect map to the closest equivalent page, 301 rules, the canonical, hreflang, sitemap and internal link updates, the Search Console change of address step, and post-launch checks that crawl every old URL. Use when the user is changing domain, moving to HTTPS, switching CMS or platform, restructuring URLs, merging sites or relaunching a site, or asks how to avoid losing traffic in a migration.
license: MIT
metadata:
  version: "1.0"
---

# Site migration

Keeps rankings through a move by making sure every old URL reaches its closest new equivalent in one permanent redirect, and that the new site tells search engines the same things the old one did. The owner gets an inventory, a redirect map with server rules, an update list, and a verification run to repeat after launch.

## Inputs

- Type of move: domain, subdomain, protocol (HTTP to HTTPS), URL structure, platform or CMS, merge or split. Ask which; Google advises changing one thing at a time.
- Old origin, new origin, planned launch date, and whether the new site exists on staging.
- `.seo/context.md` for stack (the redirect rules are written in its syntax), money pages and `Rules`.
- Search Console exports for the old site: pages by clicks for the last 16 months, and the top linked pages from the Links report. Without them, rank by sitemap order and money pages and say so.

## Data

- Old sitemap: `python3 scripts/seo_fetch.py sitemap <old-sitemap-url> > .seo/crawl/site-migration-<old-host>-<YYYY-MM-DD>.json`
- Old site crawl: `python3 scripts/seo_fetch.py crawl <old-sitemap-url> --out .seo/crawl/<old-host>-<YYYY-MM-DD>.jsonl --limit <url_count> --delay 1`. Above 200 pages needs the owner's yes; at 1 s delay 3,000 URLs take about 50 minutes, so run it in the background. It resumes.
- Redirect verification: `python3 scripts/verify_redirects.py .seo/crawl/site-migration-<host>-<YYYY-MM-DD>.csv --out .seo/crawl/site-migration-verify-<host>-<YYYY-MM-DD>.jsonl --limit <map_rows>`. It checks 500 rows by default, so pass the map's row count. It resumes from `--out` and skips URLs already in it: use a new `--out` file for every check day, or the results repeat the earlier run.
- New site crawl after launch, same `crawl` command on the new sitemap.
- Google's guide: [site move with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes).

All free.

## Steps

1. **Inventory.** Combine sitemap URLs, crawled URLs (`final_url` and the pages' `internal_links_out`) and Search Console pages into one list. Mark each URL with status, canonical, clicks and linking domains. Count with code. URLs with clicks or backlinks are the ones that must map correctly.
2. **Freeze the baseline.** Record clicks and impressions for the old site over the last 28 days and the same 28 days a year ago, from the owner's export, and the crawl file name. This is what post-launch numbers are compared with.
3. **Map 1:1.** For each old URL give the new URL with the closest equivalent content. Write patterns first (a path prefix, a regex), then an exceptions table. Save as `.seo/crawl/site-migration-<host>-<YYYY-MM-DD>.csv` with columns `old_url,new_url`.
   - Old URLs with no equivalent get the nearest parent or related page, or a 404 or 410 if nothing fits; the owner decides.
   - Never send everything to the home page; irrelevant redirects can be treated as soft 404s ([Google HTTP status docs](https://developers.google.com/search/docs/crawling-indexing/http-network-errors)).
   - Include URL variants that earn links: with and without trailing slash, `www`, `http`, uppercase, tracking-free versions of parameter URLs.
4. **Write the rules** as permanent redirects (301 or 308), one hop from old URL to final URL, in the stack's syntax. Example for a path prefix change on nginx: `rewrite ^/blog/(.*)$ /articles/$1 permanent;`. Adapt to the stack named in `context.md`; list every rule in the report with the file it belongs in. Keep the old domain's DNS and certificate valid so redirects keep working.
5. **Update list.** On the new site, each of these points to new URLs and none to the old host:
   - `canonical` on every page (self-referencing);
   - `hreflang` sets with return links (run the `hreflang` skill);
   - XML sitemap with new URLs; keep the old sitemap submitted for monitoring until the move is done (Google's guide);
   - internal links, navigation, footer, images and scripts, linked directly rather than through redirects;
   - JSON-LD `url`, `logo`, `sameAs` and Open Graph URLs;
   - robots.txt without staging rules (`Disallow: /`), and no `noindex` left from staging (run the `pre-launch` skill on the new site);
   - analytics and tag settings, ad and email links, social profiles, high-traffic external links the owner can edit.
6. **Staging check.** Test the rules on the staging copy or the server config with 20 mapped URLs, then run `verify_redirects.py` on the full map (`--limit` set to its row count) as soon as the rules are live. Do not launch with unmapped URLs that have clicks.
7. **Launch.** Redirects live first, new sitemap submitted second. For domain or subdomain moves, the owner submits **Change of Address** in Search Console for every verified variant of the old domain (www, non-www, subdomains). It is not used for HTTP to HTTPS, `www` to non-`www`, or path changes. Only the owner can do this; the skill gives the exact steps and does not claim it was done. Check Bing Webmaster Tools for its own site move option.
8. **Verify after launch** on day 0, 1, 7, 14 and 28. Run `verify_redirects.py` on the full map with a new `--out` file for that day. Read `problem_counts`: `no redirect`, a first hop that is not 301 or 308, chains of more than one hop, `final URL differs from the map`, a final status other than 200, `canonical points elsewhere`, `noindex`. Crawl the new sitemap and read the results as in the `crawl-index` skill.
9. **Compare traffic.** From the owner's new Search Console exports sum clicks on old plus new sites for the same 28-day window and compare with the baseline in code. Short-term fluctuation after a move is expected; a gap that persists on specific URLs is not: check their redirects first.
10. Keep redirects for at least a year, as Google recommends, and longer where old URLs still earn links. Pick up to five for **Do first** by clicks of the affected old URLs.

## Output

Artifacts first: the inventory summary (URL count, URLs with clicks, URLs with links), the redirect map path, the rule list, and the update list with owner, file and status for each item. Then the report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Site migration: <old> to <new>, <date>`, with post-launch findings. Save to `.seo/reports/site-migration-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every mapped URL with clicks was fetched after the rules went live; counts come from `verify_redirects.py` output.
- No old URL redirects to an unrelated page to make the checker pass; mismatches are listed.
- The baseline and each comparison name the export and date range.
- The Change of Address step is marked done only when the owner says so.
- URLs the crawl could not fetch are under **Not checked**.

## Do not

- Do not combine a domain move with a redesign or a CMS change in one release unless the owner insists; say the risk.
- Do not use 302 or meta refresh for a permanent move.
- Do not block the old site in robots.txt: crawlers must reach the old URLs to see the redirects.
- Do not remove redirects when the traffic looks moved.
- Do not claim the migration succeeded before day 28 data.
