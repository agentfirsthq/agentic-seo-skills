---
name: internal-links
description: Builds an internal link graph from a crawl, counts inbound links per URL, finds orphan pages and weakly linked money pages, and proposes specific links with the source page, the exact sentence to place them in, the anchor text and the target. Use when the user asks to improve internal linking, find orphan pages, strengthen a page with internal links, or asks which pages should link to a new post.
license: MIT
metadata:
  version: "1.0"
---

# Internal links

Turns a crawl into numbers (links in, depth, orphans), then writes a short list of concrete links to add. Every suggestion quotes the sentence it goes into, so the owner or a developer can apply it without searching.

## Inputs

- The site origin and the home URL.
- Money pages and pages the owner wants to rank: from the user or `.seo/context.md`. If none, ask for up to five.
- A crawl file `.seo/crawl/<host>-<YYYY-MM-DD>.jsonl`. If missing, make one.
- Maximum suggestions wanted; default 15.

## Data

- Crawl, capped and throttled: `python3 scripts/seo_fetch.py crawl <sitemap-url-or-home> --out .seo/crawl/<host>-<date>.jsonl --limit 300 --delay 1`. Each row has `requested_url`, `final_url`, `status`, `title`, `internal_links_out` (up to 200 per page). It resumes if the file exists. For sites over 300 URLs, crawl the sections the owner cares about and say so.
- Graph: `python3 scripts/link_graph.py graph <crawl.jsonl> --home <home-url> --money /pricing /signup --weak 3`.
- Sentence finder: `python3 scripts/seo_fetch.py page <source-url> --text > src.json`, then `python3 scripts/link_graph.py mentions src.json --terms "<phrase>" "<phrase>"`.

All free.

## Steps

1. Crawl, then run `link_graph.py graph`. Read `crawled_ok` against the sitemap size. The counts are lower bounds when the crawl was capped; the output says so and the report must too.
2. **Orphans.** `orphans` lists crawled 200 pages no other crawled page links to. A page in the sitemap but orphaned is a `medium` finding if it should rank. Pages that are intentionally standalone (campaign pages, thank-you pages) are not findings; ask.
3. **Weak money pages.** `money[].weak` is `true` when unique linking pages are below `--weak` (default 3, a convention). Look at `depth` too: a money page at depth 4 or more, or `unreachable_from_home`, is weak even with some links.
4. **Broken structure.** `links_to_redirects` lists pages linking to a URL that redirects; propose the final URL as the link target. Pages in the crawl with a non-200 status are not link targets.
5. **Pick targets**: weak money pages first, then orphans worth ranking, then new posts. Use `title` and the page's H1 to know what each target is about.
6. **Pick sources**: pages that are already relevant, have inbound links of their own (high `inlinks`) and are not far from the home page. Prefer a body paragraph over the footer or a sidebar: Google asks for links in context, with descriptive anchor text ([link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)).
7. **Find the sentence.** For each candidate source, fetch its text and run `mentions` with the target's topic phrases. If a sentence already names the topic, link that phrase. If no sentence does, write one new sentence and mark it `new sentence`; do not force a link into an unrelated paragraph.
8. **Anchor text.** Short, descriptive, natural to the sentence, and not the same exact string on every link to one target. "Click here" and a bare URL are not anchors. Use real `<a href>` elements.
9. Skip a suggestion when the source already links to the target (`links_already_on_page`, or check `internal_links_out`) or when the target is `noindex` or canonicalized away.
10. Cap the list at the requested maximum, ordered by target importance. Group several sources for one target under that target.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Internal links: <site>, <date>`. Start with a numbers block from the script: pages crawled, orphans, money pages with their links-in and depth. Then one entry per suggestion:

```markdown
### Link to /pricing from /blog/churn-guide
- **Source text (quoted):** "Teams on small plans usually cancel in the first 60 days."
- **Change:** link "small plans" -> https://example.com/pricing
- **Why:** target has 1 inbound link and depth 3; source has 14 inbound links and depth 1
```

Save to `.seo/reports/internal-links-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every quoted source sentence was found in the fetched text of that page on this run.
- Source and target were fetched in the crawl with status 200 and are indexable.
- No suggestion duplicates an existing link.
- The report says how many pages the crawl covered and whether the counts are partial.
- No more suggestions than the cap, and none with an invented sentence unless marked `new sentence`.

## Do not

- Do not add sitewide footer or sidebar links to push one page; they carry no context for the target and are not what this skill proposes.
- Do not use keyword-stuffed or identical anchors on every link.
- Do not claim a link will lift a ranking by a number of positions.
- Do not link to redirects, 404s or noindex pages.
