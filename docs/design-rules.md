# Design rules

Every skill in this repo follows these rules. Each one exists because a public SEO skill broke without it; [lessons.md](lessons.md) has the cases.

## 1. Fetch, then judge

No finding without a fetched source. A finding names the URL, the HTTP status and the exact snippet it was judged on. If a page could not be fetched, it goes under **Not checked**, never under findings.

Why: a prompt-only audit asked to "find SEO issues" returned 20 findings, 8 of which did not exist; the agent never opened some of the URLs it reported on.

## 2. Raw HTML first

Title, meta, canonical, robots, hreflang and JSON-LD are read from the raw HTML the server sends (`seo_fetch.py page`). Never judge `<head>` or structured data from a markdown conversion of the page: those tools drop `<head>`.

A full render is needed only when the raw HTML is an empty shell (`empty_shell_suspect: true`); say in the report which mode was used. The `rendering` skill renders on purpose, to measure raw against rendered text (rule 3).

## 3. Rendering is measured, not guessed

Server-rendered vs client-rendered is decided by comparing visible text in the raw HTML with visible text after rendering. Never decide it from the framework name, the CMS, or the number of script tags alone.

## 4. Numbers come from code

Scores, counts, deltas, shares and clusters are computed by a script or returned by a tool. The model explains numbers; it does not produce them. A skill that needs a number it can't compute says so.

## 5. Absence is explicit

Three states, never merged:

- **found**: the value exists, with evidence;
- **not found**: checked, and the value is absent;
- **not checked**: no data, fetch failed, tool not connected, or out of budget.

"Not in the top 20 checked" is not "not ranking". A blank is not a zero.

## 6. One job per skill, fixed output

A skill does one thing and ends in the report shape from [report-format.md](report-format.md). Two runs on the same site produce the same sections, the same fields, the same severity scale.

## 7. Verify before reporting

Before a report goes to the owner, every finding is re-checked against its evidence: is the URL indexable, is the noindex intentional, does the snippet still say that. Findings that fail are dropped, not softened. The `verify-findings` skill does this pass; other skills call it or repeat its checklist.

## 8. Paid data is optional, priced and capped

Free sources come first. A paid call (DataForSEO, an AI engine API) states its estimated cost before it runs, runs only after the owner agrees or within a cap the owner set in `.seo/context.md`, and reports what it spent.

## 9. Changes, not essays

A finding ends in a fix someone can apply: the exact title, the redirect rule, the JSON-LD block, the paragraph and anchor for a link. Advice without an applicable change is cut.

## 10. Hygiene

- `description` is plain text: no XML or HTML tags, no angle brackets.
- No hooks, no global settings, no pinned models.
- Skills name no vendor's MCP tools; they call scripts in the skill or the agent's own tools.
- No upsells, affiliate links or calls to buy links.
