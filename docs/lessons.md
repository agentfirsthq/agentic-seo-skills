# Lessons

The [design rules](design-rules.md) come from how public SEO skill packs failed in their issue trackers, in reviews and in benchmarks. This page keeps the cases.

## Findings that did not exist

- An agent asked to "find SEO issues" on a site returned 20 findings; 8 did not exist, and some URLs in the report had never been fetched. Chat agents retrieved 30–40% of the URLs they were given. ([source](https://aloha.digital/blog/building-seo-ai-agent-skills/))
- An audit reported llms.txt and a Google business profile as missing when both existed. ([geo-seo-claude#72](https://github.com/zubair-trabzada/geo-seo-claude/issues/72))

Rule: every finding cites the fetched URL, its status and the bytes it was judged on. Anything not fetched is **not checked**.

## Head tags read from the wrong source

- A web-fetch tool that converts pages to markdown dropped `<head>`. JSON-LD was reported missing, and the score fell after a correct fix. ([geo-seo-claude#16](https://github.com/zubair-trabzada/geo-seo-claude/issues/16))

Rule: title, meta, canonical, robots, hreflang and JSON-LD come from the raw HTML.

## Rendering guessed from the stack

- A server-rendered WordPress site was called JavaScript-only. ([geo-seo-claude#19](https://github.com/zubair-trabzada/geo-seo-claude/issues/19))
- On a single-page app, 5 of 6 subagents reported "zero content" because each fetched the raw shell on its own. ([claude-seo#11](https://github.com/AgriciDaniel/claude-seo/issues/11))

Rule: compare visible text in raw and rendered HTML. Detect an empty shell once, render once, and give every check the same result.

## Numbers made by the model

- Scores and keyword clusters computed by the model changed between runs. ([claude-seo#321](https://github.com/AgriciDaniel/claude-seo/issues/321))

Rule: scripts and tools produce numbers; the model explains them.

## Blank read as zero

- A rank check returned nothing below about position 12, and the blank read as "not ranking". ([open-seo#362](https://github.com/every-app/open-seo/issues/362))

Rule: found, not found and not checked are separate states. "Not in the top 20 checked" is not "not ranking".

## Different report every run

- The same prompt twice gave different sections, severity labels and findings. Fixed output fields made the fourteenth run match the first, and a reviewer pass was the largest single quality gain. ([source](https://aloha.digital/blog/building-seo-ai-agent-skills/))

Rule: one report format, one severity scale, and a `verify-findings` pass before anything reaches the owner.

## Crawling breaks first

- Plain HTTP clients get blocked by CDNs; crawls over 200 pages crash without throttling and checkpoints. ([source](https://aloha.digital/blog/building-seo-ai-agent-skills/))

Rule: `seo_fetch.py crawl` waits between requests, writes each page as it goes and resumes where it stopped.

## Packs that break on install or on vendor changes

- A plugin failed validation because a skill description contained XML tags. ([Illyism/seo-skills#8](https://github.com/Illyism/seo-skills/issues/8))
- A schema hook fired in every project, and pinned models aged out. ([claude-seo#321](https://github.com/AgriciDaniel/claude-seo/issues/321))

Rule: plain-text descriptions, CI validation, no global hooks, no pinned models, and skills call their own scripts rather than a vendor's tool names.

## Paid keys that leave skills inert

- In one popular pack, 8 of 33 skills did nothing without paid API keys.

Rule: every skill runs on free data. Paid data adds to a result; it is never the only path.

## What worked

- Internal-link suggestions built from real crawl and Search Console data: 270 reviewed, 99.6% approved. A 12-month Search Console comparison found pages losing clicks at a stable position that a 6-month view hid. ([source](https://www.webyes.com/blogs/ai-seo-agents/))
