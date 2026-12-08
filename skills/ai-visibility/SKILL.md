---
name: ai-visibility
description: Measures whether AI answer engines (ChatGPT, Perplexity, Gemini, Claude) mention, cite or recommend the brand for the questions its buyers ask, stores each run as JSON, computes mention, citation and recommendation share per engine and the change since the last run, and maps every lost question to the page that should answer it. Use when the user asks if AI mentions the brand, asks to track AI visibility or share of voice in AI answers, or asks why ChatGPT or Perplexity recommend competitors instead.
license: MIT
metadata:
  version: "1.0"
---

# AI visibility

Asks AI answer engines the questions buyers ask and records whether the brand is mentioned, cited with a link, or recommended. The owner gets shares per engine, the change since the previous run, the questions where competitors win, and the page that should answer each lost question.

## Inputs

- `.seo/context.md`: brand names and spellings, domain, product, audience, competitors. If missing, ask for them first; the questions depend on them.
- Which engines to query and whether the owner has API keys (an environment variable per engine). With no keys, use the manual pack in step 4.
- The previous run file in `.seo/ai-visibility/`, if any.

## Data

- Questions: `.seo/ai-visibility/questions.md`, written in step 1.
- Engines through their APIs, only when a key exists. Query each with its web-search or grounding feature switched on, since answers without search do not show citations:
  - OpenAI Responses API with the web search tool;
  - Perplexity Sonar models (answers come with a citations list);
  - Gemini API with Google Search grounding;
  - Anthropic Messages API with the web search tool.
  Tool names, model names and response fields change. Read the engine's current API documentation before writing the call; do not rely on memory.
- Run file: `.seo/ai-visibility/<YYYY-MM-DD>.json`. Shape: `run_date`, `brand` (list of names), `domain`, `competitors` (list), and `records`, each with `question`, `engine`, `mode` (`api` or `manual`), `answer_text`, `cited_urls`, `brand_mentioned`, `brand_cited`, `brand_recommended`, `competitors_mentioned`.
- Scoring: `python3 scripts/score.py enrich <run.json>` fills `brand_mentioned`, `brand_cited` and `competitors_mentioned` by matching names and the domain; `python3 scripts/score.py report <run.json> [--prev <previous.json>]` prints the shares.
- Page facts for the fix step: `python3 scripts/seo_fetch.py page <url>`.

## Steps

1. **Questions.** Write 10 to 30 questions a buyer would ask before choosing a product like this one, in the buyer's words, not the brand's: category ("best X for Y"), comparison ("A vs B"), problem ("how do I stop..."), and 2 to 3 brand questions ("is <brand> good for..."). Group them by intent. Save as `.seo/ai-visibility/questions.md`, one per line under the group heading. Ask the owner to approve the list; it fixes what the report measures and changes should be rare, because a changed list breaks comparison with earlier runs.
2. **Cost.** Before any API call, state the number of calls (questions times engines), the model for each, and the price per call from the engine's current pricing page. Wait for a yes. Do not exceed the stated count.
3. **API run.** For each question and engine with a key, send the question as an ordinary user message with search enabled. Store the full answer text and every cited URL. Failed calls go into a separate top-level `errors` list, not into `records`, because an empty answer would count as a miss; retry once at most and list the pairs under Not checked.
4. **Manual pack (no key, or to cover engines without API access).** Print the questions as a numbered list and ask the owner to paste each into the chat UI of the engine, signed out where possible, in a fresh chat per question, and paste the answer plus the visible sources back. Save pasted answers as records with `mode: "manual"`. Report API and manual modes separately; they are not comparable.
5. **Score.** Run `enrich`, then read every answer for the one judgment the script cannot make: set `brand_recommended` to `true` when the engine presents the brand as a suitable or preferred choice, `false` when it is only listed or criticized. Quote the sentence in the report. Then run `report`, with `--prev` when a previous file exists.
6. **Read the report.** Per engine and mode: mention share, citation share, recommendation share. Compare deltas only on questions present in both runs, as the script does. AI answers vary between runs and between users: one run is a sample, not a measurement. State the sample size per engine, repeat the script's noise note, and say that a move under about 10 points is within run-to-run noise. Also read `most cited domains` (which sites the engines cite in this category), `competitor mentions`, and the `lost:` lines (questions where the brand appeared in the previous run and not now). For the lost-to-competitor list, filter records where `brand_mentioned` is false and `competitors_mentioned` is not empty.
7. **Map questions to pages.** For each lost question, pick the page of the site that should answer it, or state that none exists. Fetch that page. Check: does it answer the question in its first paragraph, is it in raw HTML, can the engines' bots crawl it (use the ai-crawler-access skill), is the brand named in plain text next to the answer. For cited domains that are not the brand's, note the page type (review site, forum thread, comparison article) as places the brand is absent from.
8. **Fixes.** Each is a change to a page or a content gap: rewrite the opening of page X to answer question Q, add a comparison page for A vs B, correct a wrong fact an engine stated about the brand (quote the answer), earn a mention on a cited third-party page (use the link-earning skill). Do not promise that a fix changes any engine's answer.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `AI visibility: <brand>, <date>`. Put a table first: `question | engine | mentioned | cited | recommended | who won`. Then the shares block from `score.py`, the delta against the previous run, the question-to-page map, and findings. Save to `.seo/reports/ai-visibility-<YYYY-MM-DD>.md`; keep the run JSON in `.seo/ai-visibility/`.

## Checks before reporting

- The number of API calls made equals the number approved, and the report states it.
- Every share comes from `score.py` output of this run; every `brand_recommended: true` has a quoted sentence.
- Answers that came from the chat UI are labeled `manual` and not mixed with API shares.
- Brand name variants, including common misspellings and the domain, were in `brand` before `enrich` ran.

## Do not

- Do not call an API without a stated cost and a yes.
- Do not change the question list between runs without saying that deltas are no longer comparable.
- Do not add brand-name questions beyond the 2 to 3 in step 1; they measure recall, not buyer discovery.
- Do not treat API answers as identical to what signed-in users see in the chat product.
- Do not fabricate answers, citations or shares for engines that were not queried; list them under Not checked.
