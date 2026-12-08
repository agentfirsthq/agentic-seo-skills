---
name: citability
description: Scores how easy a page is to quote in an AI answer (answer-first passages, self-contained paragraphs, named entities, numbers with sources, dates, question headings, lists and tables) with a script for the measurable parts and quoted passages for the rest, then rewrites the weakest passages. Use when the user asks to make a page citable or quotable by ChatGPT, Perplexity, Gemini or AI Overviews, asks for answer-engine or generative engine optimization of a page, or asks why AI answers do not quote the page.
license: MIT
metadata:
  version: "1.0"
---

# Citability

Measures the properties of a page that make a passage easy to lift into an answer, judges the properties a script cannot, and rewrites the weakest passages. The owner gets a score split into measured and judged parts, with every judged point backed by a quoted passage, and replacement text for the worst passages.

This is a content-quality check, not a ranking system. No AI engine publishes a citation formula; the measures below are conventions drawn from how answer passages are usually written and from Google's guidance that helpful, accurate, original content is what its AI features draw on ([AI features](https://developers.google.com/search/docs/appearance/ai-features)). Say so in the report.

## Inputs

- The URL and the question or questions the page should answer. Ask once; if unknown, take the H1 and the first H2s and mark them `inferred`.
- `.seo/context.md` for the brand, audience and competitors. Missing is fine.
- Optionally, a competitor URL that AI answers cite for the same question, to compare.

## Data

- Raw HTML facts: `python3 scripts/seo_fetch.py page <url>` for `status`, `empty_shell_suspect`, `jsonld`, `headings`.
- Measured part: `python3 scripts/citability.py <url>`. It reads the raw HTML (inside `main` or `article` if present, otherwise the body without nav, header, footer and aside) and returns paragraph sizes, first-paragraph length, share of paragraphs that open with a dependent word ("This", "It", "However"), question headings, numbers per 100 words, outbound source links, attribution phrases, lists, tables and date signals, plus 50 points of measured score.
- The judged part: five items scored 0, 1 or 2 by reading the page (see step 4); pass them back with `--judged '{"specific_evidence":1,"unique_information":0,"entity_clarity":2,"freshness":2,"tone_neutral":1}'` to get the total of 100.

All free.

## Steps

1. Fetch the page. If `empty_shell_suspect` is `true`, stop: AI fetchers mostly read raw HTML, so the page has nothing to quote. Report that as the only finding and hand off to a rendering fix.
2. Run `citability.py`. Note `content_scope`; if it fell back to the body, the counts may include page chrome.
3. Read the `metrics` against these conventions (cut-offs are this skill's, not an engine's):
   - first paragraph under the H1: 20 to 80 words and answers the page's question directly;
   - paragraphs of 20 to 120 words, each understandable without the one before;
   - fewer than 10 percent of paragraphs opening with a pronoun or connective that depends on earlier text;
   - question-form H2 and H3 where users ask questions (at least some; not every heading);
   - figures stated with who measured them and when; lists for steps, tables for comparisons;
   - a visible publication or update date.
4. **Judge five items from quoted text.** For each, quote the passage that justifies the score, 0 (absent), 1 (partly) or 2 (clear):
   - `specific_evidence`: claims name a source, a method or a figure rather than "many" or "studies show";
   - `unique_information`: the page says something not on the first page of results for the query (original data, first-hand experience, a clear definition or decision rule); compare with a web search of the query;
   - `entity_clarity`: the page says plainly what or who the subject is, in full names, not only "we" and "our tool";
   - `freshness`: dates and figures are current for the topic;
   - `tone_neutral`: passages read as statements of fact, not as sales copy.
5. Pick the five weakest passages: long paragraphs from `paragraphs_over_120_words`, dependent openers from `dependent_paragraph_examples`, vague claims, and a missing first-paragraph answer.
6. **Rewrite each passage.** Keep the facts the page already supports. Lead with the answer in one sentence, name the subject in full, put the number and its source in the same sentence, and keep it to one idea per paragraph. Do not add figures, sources or quotes the owner cannot back; where a number is needed and missing, write `[needs source: ...]`.
7. If a competitor URL was given, run the script on it and compare only the measured parts.
8. Run `citability.py` again on the changed page after the owner publishes, to show the measured delta.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Citability: <url>, <date>`. Put the artifact first: a table `passage (quoted) | problem | rewrite`. Then the score block: measured points per component from the script, judged points with the quote behind each, total of 100. Findings follow, each tied to a quoted passage. Save to `.seo/reports/citability-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every judged point has a quote from the fetched page.
- Rewrites contain no fact absent from the page, `.seo/context.md` or a source the owner supplied.
- The report says the score is a convention and cannot predict citations; it names which AI engine, if any, was observed citing the page (leave blank if none was checked).
- Numbers in the score block match the script output of this run.
- The page was read from raw HTML, and the report states it.

## Do not

- Do not promise citations, a rank in AI answers or a traffic change.
- Do not add schema, FAQ blocks or llms.txt as a citability fix; Google says its AI features need no special markup or AI text files such as llms.txt.
- Do not fill a page with question headings, statistics or quotes that do not belong to its subject.
- Do not invent statistics or sources in a rewrite.
- Do not average the score across pages; report each page on its own.
