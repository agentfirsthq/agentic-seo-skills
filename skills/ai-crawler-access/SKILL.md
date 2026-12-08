---
name: ai-crawler-access
description: Checks whether AI crawlers and AI search bots can read a site (robots.txt rules per bot, training vs search vs user-triggered fetchers, Content-Signal, llms.txt, markdown alternates, content in raw HTML, CDN or firewall blocking by user agent) and returns a decision table, a robots.txt snippet and an llms.txt draft. Use when the user asks whether ChatGPT, Claude, Perplexity or Gemini can crawl the site, whether to block or allow GPTBot or ClaudeBot, how to set up llms.txt, or why AI answers do not mention the site.
license: MIT
metadata:
  version: "1.0"
---

# AI crawler access

Finds out which AI bots can fetch the site, what they would see if they did, and which of them the owner wants to allow. The owner gets a table with one decision per bot, a robots.txt snippet that encodes it, and a draft llms.txt.

## Inputs

- The origin and three pages that matter: a money page, a guide or blog post, the home page.
- The owner's goal, asked once: appear in AI answers and AI search, stay out of model training, or both. A decision on training is the owner's, not the agent's.
- Whether the site sits behind a CDN or firewall (Cloudflare, Fastly, Akamai, a WAF plugin); from `.seo/context.md` or ask.

## Data

- Rules per bot, Content-Signal lines and llms.txt status: `python3 scripts/seo_fetch.py robots <origin> > robots.json`.
- Decision table and snippet: `python3 scripts/bots.py table robots.json --policy keep|search-only|open`.
- User-agent probe: `python3 scripts/bots.py probe <url>` fetches the URL as a browser, Googlebot, Bingbot and the main AI bots and compares status and size.
- llms.txt check: `python3 scripts/bots.py llms <origin>`.
- Raw-HTML content: `python3 scripts/seo_fetch.py page <url> --text`; read `word_count`, `empty_shell_suspect`, `markdown_alternate`.

All free.

## Steps

1. Run `robots` and `table --policy keep`. Google treats any 4xx except 429 (404, 401, 403) as "no robots.txt", so everything is allowed: report it as a note, not a block. A 429, a 5xx or no response is treated as disallow-all while it lasts (Google stops crawling the site; after 30 days it behaves as if there were no robots.txt) and is a `critical` finding ([Google robots.txt docs](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)).
2. Classify every bot by what it does, because the decision differs:
   - **Training crawlers** collect content for model training: GPTBot (OpenAI), ClaudeBot (Anthropic), Bytespider, CCBot. Blocking them does not remove the site from AI answers that use live search.
   - **Search bots** build an index that AI search features cite: OAI-SearchBot (OpenAI says sites opted out will not appear in ChatGPT search answers), Claude-SearchBot, PerplexityBot.
   - **User-triggered fetchers** open a page because a person asked: ChatGPT-User, Claude-User, Perplexity-User. OpenAI says robots.txt rules may not apply to ChatGPT-User; Perplexity says Perplexity-User generally ignores robots.txt. A block in robots.txt may not stop them.
   - **Control tokens** with no crawler of their own: Google-Extended and Applebot-Extended. They govern how already-crawled content is used for those companies' AI products. Per Google they do not decide Google Search inclusion; Googlebot does. Confirm on [Google's crawler list](https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers).
   - **Mixed**: meta-externalagent, Amazonbot. Read the vendor's page before deciding.
   Vendor pages: [OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Perplexity](https://docs.perplexity.ai/guides/bots). Bot lists change; recheck them on the report date.
3. Ask the owner the goal, then run `table` with `--policy search-only` (allow search bots and user fetchers, block training crawlers and tokens; bots of kind `mixed`, such as meta-externalagent and Amazonbot, are blocked too, because their one user agent serves both purposes) or `open`. Show the table; the `change` column is what differs from today.
4. **Content-Signal.** If robots.txt has a `Content-Signal:` line (`search=yes, ai-input=no, ai-train=no`), report it. It states a preference ([contentsignals.org](https://contentsignals.org/)); it does not block anything, compliance is voluntary, and a missing value is not a stated preference. Google Search Console may report the line as unrecognized syntax; say so if the owner adds it.
5. **User-agent probe.** Run `bots.py probe` on the money page. A bot row that returns 403, 429 or a much smaller body than the browser row shows a CDN or WAF rule on that user-agent string. The probe comes from the agent's IP, not the vendor's: a block means the string is blocked from here, and a pass means the string is not blocked from here. The real bot may be treated differently by IP verification, so check the CDN's bot log or rules before concluding. Anthropic publishes bot tokens but no full strings, so the Claude rows use the commonly seen form.
6. **Raw HTML.** Fetch the three pages. If `empty_shell_suspect` is `true` or `word_count` is far below the rendered page, the AI bots most likely see an empty page: the vendors do not document running JavaScript for these bots, and independent tests have reported that GPTBot and ClaudeBot do not execute it. Treat raw HTML as what they read, and say this is observed behavior, not a vendor guarantee. Fix: server-render or pre-render the content.
7. **Markdown alternates.** If `markdown_alternate` is empty, say the site offers no markdown version. A `<link rel="alternate" type="text/markdown">` or a `.md` URL lets agents read the page without markup; no search engine requires it. Recommend it only for documentation or content-heavy sites.
8. **llms.txt.** Run `bots.py llms`. State plainly: llms.txt is a proposal ([llmstxt.org](https://llmstxt.org)), not a standard; Google says its AI features need no special files, AI text files included ([AI features](https://developers.google.com/search/docs/appearance/ai-features)); no major AI search vendor has documented that it uses it for ranking or citation. It is cheap and useful for coding agents and documentation sites. If the owner wants one, draft it: `# Name`, a one-line `>` summary, then `##` sections of list items of the form dash, markdown link with the page title, colon, one phrase on what the page covers, for the 10 to 30 pages that matter, every link checked at status 200.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `AI crawler access: <origin>, <date>`. After **Findings** add: the **decision table** (`bot | kind | allowed today | decision | reason`), the **robots.txt snippet** in a fenced block (groups for the bots to block, plus any `Content-Signal` line the owner chose), and the **llms.txt draft** if requested. Save to `.seo/reports/ai-crawler-access-<YYYY-MM-DD>.md`.

## Checks before reporting

- Before delivering, the snippet was re-read against the per-bot table: every bot to block has its own group, and `User-agent: *` is intact. After it is live, rerun `seo_fetch.py robots` to confirm.
- Every probe finding names the user-agent string, status and byte count; none claims the real vendor bot is blocked.
- Vendor behavior statements cite the vendor page and say whether robots.txt applies.
- Every link in the llms.txt draft returned 200.

## Do not

- Do not block Googlebot or Bingbot while editing AI bot rules; keep `User-agent: *` groups intact.
- Do not tell the owner that blocking GPTBot or Google-Extended removes the site from AI answers or from Google Search.
- Do not present llms.txt or Content-Signal as something that guarantees citations or blocks scraping.
- Do not use IP-spoofing or fake verification to test a firewall.
