---
name: rendering
description: Measures whether a site is server-rendered or client-rendered by comparing the raw HTML a crawler receives with the page after JavaScript runs in a headless browser, then reports what search crawlers and AI bots miss (text, links, head tags, structured data) and how to fix it. Use when the user asks if their site is JavaScript-rendered, why Google or ChatGPT does not see page content, whether React, Next.js, Vue or a single-page app hurts SEO, or when seo_fetch reports an empty shell.
license: MIT
metadata:
  version: "1.0"
---

# Rendering check

Decides server-rendered versus client-rendered from measurement, never from the framework. It compares what the server sends with what a browser builds, page type by page type, and lists what is missing for crawlers that read only the raw HTML. The owner gets a verdict per template and the exact change that moves critical content into the initial HTML.

## Inputs

- The site URL or `.seo/context.md`. Money pages and the stack help pick pages.
- Pages to test. If none are given, take the home page, one URL per template from the sitemap (first path segment), and each money page. Up to 10 pages.
- A headless browser the agent has (Playwright, Puppeteer, a browser tool). If there is none, stop and say rendering could not be measured; do not guess.

## Data

- Raw HTML as a browser and as Googlebot: `python3 scripts/seo_fetch.py page <url> --text` and `... page <url> --ua googlebot`. Read `word_count`, `links_internal`, `title`, `headings`, `canonical`, `meta_robots`, `jsonld`, `empty_shell_suspect` and `text`.
- Rendered page: load the URL in the browser, wait for the network to be idle plus 3 seconds, then run in the page:
  ```js
  (() => { const c = document.body.cloneNode(true); c.querySelectorAll('script,style,noscript,template').forEach(n => n.remove());
    const t = c.textContent.replace(/\s+/g, ' ').trim();
    const internal = [...document.querySelectorAll('a[href]')].filter(a => { const h = a.getAttribute('href').trim(); return h && !/^(#|javascript:|mailto:|tel:)/.test(h) && new URL(a.href).origin === location.origin; });
    return { title: document.title, h1: [...document.querySelectorAll('h1')].map(h => h.textContent.trim()), words: (t.match(/\w+/g) || []).length, links_internal: internal.length,
      canonical: [...document.querySelectorAll('link[rel=canonical]')].map(l => l.href), robots: document.querySelector('meta[name=robots]')?.content ?? null,
      jsonld: document.querySelectorAll('script[type="application/ld+json"]').length, text: t }; })()
  ```

All free.

## Steps

1. Fetch each page raw (browser and Googlebot user agents). If status, title, canonical or `meta_robots` differ between the two, record it and keep both values.
2. Render each page and run the snippet. Save raw and rendered numbers side by side.
3. Compute with code, for each page: `python3 -c "print(round(<raw word_count> / <rendered words>, 2), <rendered links_internal> - <raw links_internal>)"`. Use the same page state for both.
4. Check content presence, not only counts: take 5 sentences from the rendered `text` that are in the main content (not menus) and test whether each appears in the raw `text`. Report "5 of 5", "2 of 5", and so on.
5. Verdict per page, using these thresholds (convention, not a Google rule):
   - words ratio 0.9 or more and 5 of 5 sentences in raw: server-rendered;
   - ratio between 0.5 and 0.9 or 3 or 4 sentences: partly client-rendered; name what is missing;
   - ratio below 0.5 or 2 or fewer sentences: client-rendered; crawlers that skip JavaScript see an empty page.
6. Head and directives. Compare raw and rendered `title`, `canonical`, robots. Values that exist only after rendering are `high`; a canonical set by JavaScript must equal the one in the HTML, which Google also states. A `noindex` in the raw HTML that JavaScript removes is `critical`: Google may skip rendering a page whose raw robots meta says `noindex`, so the page can stay out of the index ([Google JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)).
7. Links. Google generally follows only `<a>` elements with an `href` ([Google link docs](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)). Internal links built from `<button>`, `<span>`, `onclick` or `href="javascript:..."` are not reliably followed by anyone. Proper `<a href>` links that exist only after rendering are found by Googlebot after rendering but are invisible to crawlers that read raw HTML. Primary navigation or listing links affected is `high`.
8. Structured data: compare raw `jsonld` with the rendered count. JSON-LD added by JavaScript is allowed for Google but invisible to raw readers; mark it `medium`, `high` if rich results depend on it.
9. Who misses what. Googlebot renders JavaScript but later than the first fetch, so slow or failing scripts delay or lose content. Bing says Bingbot renders JavaScript with an Edge-based engine ([Bing Webmaster Blog](https://blogs.bing.com/webmaster/october-2019/The-new-evergreen-Bingbot-simplifying-SEO-by-leveraging-Microsoft-Edge)) but still advises serving critical content pre-rendered; AI crawlers are not documented as rendering reliably. Treat the raw HTML as the only layer AI crawlers read and label this an assumption. Server logs showing the agent's requests are the only proof for a given bot.
10. Fix per template, in this order of preference: server-side rendering or static generation of the routes; prerendering at build time; rendering the critical content (title, canonical, robots, H1, main text, internal links, JSON-LD) in the initial HTML while hydrating the rest. Dynamic rendering (bot-only prerender) is a workaround that [Google does not recommend](https://developers.google.com/search/docs/crawling-indexing/javascript/dynamic-rendering). Links become `<a href="/path">` with real paths. Content behind clicks or scroll events must be in the DOM at load or reachable on its own URL.
11. Rank by traffic: money templates first. Pick up to five for **Do first**.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Rendering: <host>, <date>`, with a table before the findings: URL, template, raw words, rendered words, ratio, sentences in raw (n of 5), verdict. Every finding states the mode: raw or rendered. Save to `.seo/reports/rendering-<YYYY-MM-DD>.md`.

## Checks before reporting

- Raw and rendered numbers come from the commands above, with the page state recorded (wait time, viewport).
- The verdict is not based on the framework, CMS or number of script tags.
- The sample covers each template; templates not tested are under **Not checked**.
- A `noindex` or canonical difference was confirmed in the raw response, not in the browser.
- Anything about AI bots is labeled an assumption unless a log line or bot documentation supports it.

## Do not

- Do not call a site client-rendered because it uses React, Next.js or any framework.
- Do not judge `<head>` or JSON-LD from the rendered DOM alone; compare it with raw.
- Do not recommend dynamic rendering as the primary fix.
- Do not claim a specific AI crawler does or does not run JavaScript without evidence.
