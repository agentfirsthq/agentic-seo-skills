---
name: content-writer
description: Writes or rewrites a web page or article from a content brief and the owner's facts. The answer comes first, headings are the questions searchers ask, claims carry sources, and the output includes title, meta description and schema suggestions plus a list of claims a human must verify. Use when the user asks to write a blog post, guide, landing page copy or article, to draft a page from a brief, or to rewrite a page so it answers the query directly.
license: MIT
metadata:
  version: "1.0"
---

# Content writer

Drafts one page from a brief and from facts the owner supplies or the agent can source. The draft answers the query in its first paragraph, uses the owner's voice, and marks every claim that has no source. The owner gets the draft, the claims a person must fact-check before publishing, and the title, meta description and schema to ship with it.

## Inputs

- A brief from `content-brief` (`.seo/reports/content-brief-<slug>-<date>.md`). Without one, run `content-brief` first for the query; do not write from the keyword alone.
- The owner's facts: product details, prices, data, first-hand experience, screenshots, customer quotes. Ask for them when the brief lists "owner-only facts". Facts not given are not invented; the section is left with a `[VERIFY: ...]` marker or cut.
- Voice from `.seo/context.md` (Audience, Rules) and two or three existing pages of the site, fetched with `python3 scripts/seo_fetch.py page <url> --text`. Note sentence length, person ("we" or "you"), and terms the site uses.
- For a rewrite: the current page, fetched the same way. The URL stays.

## Data

- The brief and the owner's facts.
- Sources for outside facts: pages fetched with `python3 scripts/seo_fetch.py page <url> --text`, primary sources first (the company's own documentation, the standard, the study itself). Free.
- No paid data is needed.

## Steps

1. Read the brief. Fix the query, the intent, the page format and the outline. If the owner's facts do not cover a required section, say so before writing.
2. Write the opening: the first paragraph under the H1 answers the query in 40 to 60 words with the specific answer, not a preview of the article. A convention for readers and answer engines, not a Google rule.
3. Use the outline's H2s as headings, phrased as the question or phrase a searcher uses. Each section starts with its answer, then the detail. Keep paragraphs short and use a list or a table only when the content is a list or a comparison.
4. Make it specific. Every section carries at least one concrete item: a number with its source, a named example, a step with its exact setting, a screenshot the owner provides. Prefer one verifiable fact to three general statements.
5. Source outside facts. Put the link in the same paragraph: `according to [the vendor's pricing page](https://...)`. Record the fetch date in the fact sheet at the end of the draft, not in the body.
6. First-person experience ("we tested", "in our experience") only when the owner supplied the experience. Otherwise write what the sources show, in the third person or as instructions.
7. Quotes only when the owner supplied them or the source page was fetched and shows them verbatim, with a link.
8. Remove filler. `references/banned-phrases.txt` lists the phrases the lint rejects. Cut the sentence or say the concrete thing instead.
9. Write the head and schema: one title and one meta description that says what the reader gets (Google truncates by pixel width: about 600 px for a title on desktop, roughly 50 to 60 characters, and about 920 px for a description, roughly 120 to 155 characters; a guide, not a rule), the canonical URL, and a JSON-LD suggestion that fits the page: `Article` or `BlogPosting` with `headline`, `author`, `datePublished`, `dateModified`; no `FAQPage` markup for Google, which no longer shows FAQ rich results (see the `schema` skill). A short FAQ block of visible questions and answers is still useful as on-page answers. See [Google's structured data docs](https://developers.google.com/search/docs/appearance/structured-data/search-gallery).
10. Suggest internal links from the brief: URL, anchor, location. Add 3 to 8.
11. Save the draft to `.seo/reports/content-writer-<slug>-<YYYY-MM-DD>.md` and run `python3 scripts/lint_text.py <draft.md>`. Fix every banned phrase, open placeholder and every claim in `claims_to_verify` with `sourced_in_paragraph` false (counted in `unsourced_claims`): add the source, soften to what the source supports, or cut. Rerun until it exits 0 or the remaining items are listed for the owner.
12. Build the **Claims to verify** list from `claims_to_verify` in the lint output plus any `[VERIFY: ...]` markers: each with the sentence, the source link, and what to check.

## Output

The artifact first, as described in [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md):

1. Head block: title, meta description, canonical, JSON-LD.
2. The draft in markdown.
3. **Claims to verify** (human fact-check required before publishing): sentence, source URL, what to confirm.
4. Fact sheet: each outside fact, its source URL, and the date fetched.
5. **Not checked** and **Data used**.

## Checks before reporting

- `lint_text.py` ran on the final text; the report states its result (banned phrases 0, unsourced claims 0 or listed).
- Each link in the draft was fetched and returned 200.
- No statistic, quote, price, date or first-person experience exists without a source or an owner-supplied fact.
- The first paragraph answers the query without the brief open next to it.
- The draft says it needs a human reader to confirm the claims; the owner publishes, not the agent.

## Do not

- Do not invent statistics, quotes, studies, customer stories, author credentials or hands-on experience. If a fact is missing, ask the owner or leave the marker.
- Do not produce pages in bulk from a template with the topic swapped; that is what Google's [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content) targets, whether a person or an AI writes the text.
- Do not paraphrase a competitor's page section by section.
- Do not stuff the query into headings or paragraphs; write for the reader.
- Do not publish, commit or deploy the draft unless the owner asks.
