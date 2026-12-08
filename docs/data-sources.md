# Data sources

Skills use free sources first. Paid ones are optional and follow [design rule 8](design-rules.md#8-paid-data-is-optional-priced-and-capped).

## Free

| Source | What it gives | How |
|---|---|---|
| The site itself | Raw HTML, status, redirects, head, JSON-LD, links, images | `scripts/seo_fetch.py page` |
| robots.txt, llms.txt | Rules per search and AI crawler, Content-Signal, llms.txt presence | `seo_fetch.py robots` |
| Sitemaps | All listed URLs with lastmod | `seo_fetch.py sitemap` |
| Crawl | Status, title, canonical, links for up to N pages, resumable | `seo_fetch.py crawl` |
| Rendered page | What a browser sees after JavaScript | Any headless browser the agent has (Playwright, Puppeteer, a browser tool) |
| PageSpeed Insights API | Lab metrics and field data | `https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<url>&strategy=mobile`; works without a key at low volume |
| Chrome UX Report API | 28-day field Core Web Vitals by URL or origin | Needs a free Google Cloud API key in `CRUX_API_KEY` |
| Web search | Live results, competitors, mentions | The agent's own search tool; results are a sample, not rankings |
| Search Console export | Queries and pages with clicks, impressions, position | Owner exports CSV from Search Console; skills read it if present |
| Bing Webmaster Tools export | Same for Bing | CSV export |

## Paid, optional

| Source | What it gives | Rule |
|---|---|---|
| DataForSEO | Search volume, keyword difficulty, live SERP, ranked keywords | Keys in `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD`. Estimate cost before the call, check it against the budget in `.seo/context.md`, report the spend |
| AI engine APIs | Answers with citations from ChatGPT (OpenAI), Perplexity, Gemini, Claude | Keys in `OPENAI_API_KEY`, `PERPLEXITY_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`. Without keys, skills produce a copy-paste pack for the owner instead |

API answers can differ from what a signed-in user sees in the consumer app. Reports say which one was used.
