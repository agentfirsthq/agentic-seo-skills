---
name: hreflang
description: Validates hreflang sets on a multilingual or multi-region site (HTML tags, Link headers or sitemap entries) for return links, valid language and region codes, x-default, self reference, canonical agreement and target status, then outputs corrected tags or sitemap entries. Use when the user asks to check or fix hreflang, language or country versions, why the wrong language version ranks, or Search Console reports hreflang errors.
license: MIT
metadata:
  version: "1.0"
---

# Hreflang

Fetches every URL in each alternate set and checks the set against Google's documented rules. Link graphs and code lists are checked by a script, not by reading tags. The owner gets the broken sets, the reason each is ignored, and the corrected tags to paste.

## Inputs

- The site URL or `.seo/context.md` (the `Languages and regions` key).
- Seed URLs: the home page of each language version and one page per template that has translations (product, blog, pricing).
- Which method the site uses: HTML `<link>` tags, an HTTP `Link` header, or sitemap `xhtml:link` entries. Detect it in step 1; ask only if all three are empty.

## Data

- One page's tags and headers: `python3 scripts/seo_fetch.py page <url>`. Read `hreflang`, `headers.link`, `lang`, `canonical`.
- Set validation: `python3 scripts/hreflang_check.py <seed-url> [<seed-url> ...] --max-targets 50 --delay 1`. It follows every alternate URL it finds and prints `issues` and `sets`.
- Sitemap method: `python3 scripts/hreflang_check.py --sitemap <sitemap-url> --max-targets 50`.
- Rules: [Google localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions).

All free.

## Steps

1. Run `page` on a seed. If `hreflang` is empty and `headers.link` has no `hreflang`, open the sitemap and look for `xhtml:link`. Use one method per set; Google treats the three as equivalent, and mixed methods that disagree are a finding.
2. Run `hreflang_check.py` for each seed group. Save the JSON with `python3 scripts/hreflang_check.py <seed-url> --max-targets 50 --delay 1 > .seo/crawl/hreflang-<host>-<YYYY-MM-DD>.json`.
3. Read `issues` and map each to a severity, with Google's rule behind it:
   - **No return link**: if two pages do not point to each other, the tags are ignored. `high`.
   - **Invalid code**: a language must be an ISO 639-1 code, with an optional ISO 3166-1 alpha-2 region; a region alone is invalid; `UK`, `EU`, `UN` and codes like `es-419` are not valid. Script codes such as `zh-Hant` work. Ignored tags: `high`.
   - **Not fully qualified**: values need protocol and host; relative and protocol-relative URLs are not allowed. `high`.
   - **No self reference**: each version must list itself and all others. `medium`.
   - **Target not a clean 200**, redirecting or `noindex`: the alternate cannot be served in results. `high`.
   - **Same hreflang to different URLs**: conflicting signals. `high`.
   - **No x-default**: recommended as the fallback for users matching no listed language; `low` unless there is a language selector page, then `medium`.
4. **Canonical agreement.** The script flags a target whose canonical points elsewhere. Convention: put hreflang only on canonical URLs and make each language version self-canonical; a version that canonicalizes to another language removes itself from the set. Template-wide, this is `critical`: one language version cannot rank.
5. **Language of the content.** For each version, compare `lang` with the hreflang code of its self entry; a mismatch is `low`. Fetch 3 versions with `page <url> --text` and confirm the text is in the declared language. Google treats localized versions as duplicates when the main content is not translated; list untranslated versions as `needs check`.
6. **Automatic redirects.** A version that redirects by IP or `Accept-Language` can hide other versions from crawlers. `page` shows the redirect chain for a plain request; report any seed whose final URL is a different language.
7. **Coverage.** The script follows at most `--max-targets` URLs and reports `pages_fetched`. Report that number. If `pages_fetched` equals `--max-targets`, the cap may have cut the run short: list the sets not covered under **Not checked**, or rerun with a higher cap. For the sitemap method, state how many `url` entries were in the sitemap and how many targets were fetched.
8. **Write corrected sets.** Every page in a set carries the same block, one line per version including itself, plus `x-default`:
   ```html
   <link rel="alternate" hreflang="en" href="https://example.com/en/pricing" />
   <link rel="alternate" hreflang="de" href="https://example.com/de/preise" />
   <link rel="alternate" hreflang="x-default" href="https://example.com/en/pricing" />
   ```
   For the sitemap method, the same entries go inside each `url`, with `xmlns:xhtml="http://www.w3.org/1999/xhtml"` on `urlset`:
   ```xml
   <xhtml:link rel="alternate" hreflang="de" href="https://example.com/de/preise" />
   ```
   Give the full block for each template once and name the file or template where it is generated. Do not write site files unless the owner asks.
9. Rank by the number of language versions that cannot rank and by money pages affected. Pick up to five for **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Hreflang: <host>, <date>`. Add a table before the findings: set (seed URL), versions found, method, issues count. Each finding lists the failing set, the script's `problem` and values, and the corrected block. Save to `.seo/reports/hreflang-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every issue comes from `hreflang_check.py` output, with the seed and target URLs.
- Return-link failures were confirmed by fetching the target with `page` and reading its `hreflang`.
- Each corrected block lists every version, the page itself and `x-default`; tell the owner to rerun `hreflang_check.py` after deploy.
- Methods are named per set; sets that could not be fetched are under **Not checked**.

## Do not

- Do not validate hreflang from a markdown conversion of the page; `<head>` is dropped.
- Do not say a code is valid because it looks plausible; check the script's `problem` field and the ISO lists.
- Do not add hreflang to non-canonical or `noindex` URLs.
- Do not claim a ranking effect; hreflang chooses among equivalent versions and does not add rankings.
- Do not cover Bing's language targeting here; this skill follows Google's documentation.
