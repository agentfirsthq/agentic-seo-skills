---
name: page-speed
description: Measures Core Web Vitals with real-user field data first (CrUX through the PageSpeed Insights and CrUX APIs) and lab data second, groups results by page template, and names the concrete cause per element, such as a lazy-loaded LCP image, render-blocking CSS or images without dimensions. Use when the user asks about page speed, Core Web Vitals, LCP, INP or CLS, a slow site, a failing PageSpeed score, or whether speed hurts rankings.
license: MIT
metadata:
  version: "1.0"
---

# Page speed

Reports how real visitors experience the site, then uses lab runs to find the cause. Results are grouped by template so one fix covers many pages. The owner gets which templates fail which metric at the 75th percentile, the element responsible, and the change that fixes it.

## Inputs

- The site URL or `.seo/context.md`.
- Pages to test. Default: the home page, each money page, and one representative URL for each of the 3 largest templates in the sitemap (first path segment, a convention). If the owner has a Search Console export, take the most-clicked URL per template.
- `CRUX_API_KEY` in the environment for the CrUX API. Missing is fine: PageSpeed Insights returns the same field data. Optional `PSI_API_KEY` raises the PageSpeed quota. Never write a key to `.seo/` or to the report.

## Data

- PageSpeed Insights, per URL and strategy (`mobile` first, then `desktop`):
  `curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<url>&strategy=mobile&category=performance" -o .seo/crawl/page-speed-<host>-<slug>-<strategy>-<YYYY-MM-DD>.json`, one file per URL and strategy (add `&key=$PSI_API_KEY` when set). Docs: [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started).
- Chrome UX Report API, 28-day field data:
  `curl -s -X POST "https://chromeuxreport.googleapis.com/v1/records:queryRecord" -H "X-Goog-Api-Key: $CRUX_API_KEY" -H "Content-Type: application/json" -d '{"url":"<url>","formFactor":"PHONE","metrics":["largest_contentful_paint","interaction_to_next_paint","cumulative_layout_shift"]}'`. A 404 means no data for that URL; repeat with `"origin":"https://example.com"`. Use `"formFactor":"DESKTOP"` for the desktop pass. Docs: [CrUX API](https://developer.chrome.com/docs/crux/api).
- Raw HTML for cause checks: `python3 scripts/seo_fetch.py page <url>` and `curl -sL <url>`.

All free.

## Steps

1. **Field data first.** From the PSI file read the field block:
   `jq '{scope: (if .loadingExperience.origin_fallback then "origin" else "url" end), field: ((.loadingExperience.metrics // {}) | map_values({p75: .percentile, category})), origin: ((.originLoadingExperience.metrics // {}) | map_values({p75: .percentile, category}))}' <file>`. Use `category` (FAST, AVERAGE, SLOW) for the verdict; the PageSpeed Insights API returns the field CLS percentile multiplied by 100 (`5` means 0.05), while the CrUX API returns it as a decimal string. Record whether the data is for the URL or only the origin.
2. **Thresholds** at the 75th percentile, per device, from [web.dev Core Web Vitals](https://web.dev/articles/vitals): LCP good at 2.5 s or less, poor above 4 s; INP good at 200 ms or less, poor above 500 ms; CLS good at 0.1 or less, poor above 0.25. A URL or origin passes when all three are good. A metric above the poor line on a money template is `high`; between good and poor is `medium`. Compare the numbers in code, not by eye.
3. **No field data** (new or low-traffic URL, no `loadingExperience` metrics): say "no field data" under **Not checked** for that URL and use the origin data if present. Lab data alone is `needs check`.
4. **Lab data, to find the cause.** Pull from the same file: `jq '{score: .lighthouseResult.categories.performance.score, lcp_ms: .lighthouseResult.audits["largest-contentful-paint"].numericValue, tbt_ms: .lighthouseResult.audits["total-blocking-time"].numericValue, cls: .lighthouseResult.audits["cumulative-layout-shift"].numericValue}' <file>`. Run each failing URL 3 times and use the median; one lab run varies.
5. **LCP cause.** Read `jq '.lighthouseResult.audits["largest-contentful-paint-element"].details' <file>` for the element. Then check in raw HTML:
   - the LCP image has `loading="lazy"` (also audit `lcp-lazy-loaded`): remove it;
   - the image lacks `fetchpriority="high"` or a preload (audit `prioritize-lcp-image`);
   - the image is a CSS background or inserted by JavaScript, so the browser discovers it late;
   - slow server response: audit `server-response-time`; web.dev treats a time to first byte of 0.8 s or less as good ([TTFB](https://web.dev/articles/ttfb));
   - render-blocking CSS or scripts in `<head>` (audit `render-blocking-resources`, items with `wastedMs`).
6. **CLS cause.** Audits `layout-shifts` and `unsized-images` name the nodes. Typical causes: images and embeds without `width` and `height` or `aspect-ratio`, banners and ads injected above content, web fonts swapping without `font-display`.
7. **INP cause.** Lab runs do not measure INP; total blocking time is only a proxy. Name the heavy scripts from audits `bootup-time` and `third-party-summary`, label them `needs check`, and say a trace of the slow interaction in DevTools would confirm the cause.
8. If an audit id above is missing, the Lighthouse version renamed it; list candidates with `jq -r '.lighthouseResult.audits | to_entries[] | select(.value.score != null and .value.score < 0.9) | .key' <file>` and read their `details`.
9. **Group by template.** One row per template: URLs tested, field p75 for each metric, category, cause. A cause shared by the template's URLs is one finding that names the template file or component.
10. Rank by money templates and failing metrics. Pick up to five for **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Page speed: <host>, <date>`, with a table first: template, device, scope (URL or origin), LCP, INP, CLS (p75 and category), verdict. Each finding names the element (selector or snippet), the metric, the measured value and the exact fix, such as removing `loading="lazy"` from `img.hero` or adding `width="1200" height="630"`. Save to `.seo/reports/page-speed-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every number says field or lab, URL or origin, device, and the date of the API response.
- No finding rests on a lab score alone. Lab-only findings are `needs check`.
- Each cause was seen in the raw HTML or an audit's `details`, not assumed.
- Mobile and desktop are reported separately.
- URLs with no field data are under **Not checked**.

## Do not

- Do not report the Lighthouse performance score as a ranking problem. Google uses Core Web Vitals in ranking systems, but relevant content still outranks a faster page ([Google page experience](https://developers.google.com/search/docs/appearance/page-experience)); say what the metric costs users, not that it caps rankings.
- Do not average mobile and desktop.
- Do not name a cause for INP from lab data without marking it `needs check`.
- Do not store the API key in any file or report.
