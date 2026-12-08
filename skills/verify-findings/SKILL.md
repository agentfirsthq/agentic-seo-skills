---
name: verify-findings
description: Reviews any SEO report before it reaches the owner. Re-fetches the evidence for each finding, checks that the page is indexable and the issue is not intentional, drops findings that do not reproduce, downgrades indirect ones to needs check, and returns the cleaned report plus a list of dropped findings with reasons. Use when the user asks to verify, double-check or fact-check an SEO report or audit, or before sending a report to a client or owner.
license: MIT
metadata:
  version: "1.0"
---

# Verify findings

A reviewer pass over a finished report, in the report format of this pack or any other. It treats every finding as a claim, re-fetches the evidence, and keeps only what reproduces. The owner gets a shorter report whose findings can be acted on, and a list of what was removed and why.

## Inputs

- The report: a file path (usually `.seo/reports/<skill>-<date>.md`) or pasted text.
- `.seo/context.md` for money pages, rules and what is intentionally noindexed. Missing is fine; ask the owner about any noindex you cannot explain.
- Raw tool output from the original run, if available (crawl JSONL, API responses).

## Data

- Raw HTML again, from scratch: `python3 scripts/seo_fetch.py page <url>` and `... page <url> --ua googlebot`.
- Robots for the path: `python3 scripts/seo_fetch.py robots <origin> --paths <path>`.
- The original crawl file in `.seo/crawl/`, when a finding quotes a count.

All free. Do not reuse the original run's fetches as evidence; fetch again, because pages change.

## Steps

1. Split the report into findings. For each, write one line: id, severity, URL or URL set, the claim, the quoted evidence, the fix.
2. **Reproduce.** Fetch the URL. For a finding on a set of pages (a template), fetch at least 5 URLs from the set, or all of them if fewer than 5, and take the count from the crawl file with a script, not from the report text. Compare the fetched field with the quoted snippet.
   - Same value: keep.
   - Different value: drop with reason "does not reproduce", quoting both values.
   - Fetch failed or status not 200: move to **Not checked**; a page that could not be fetched supports no finding.
3. **Indexability.** For every URL, read `meta_robots`, `meta_googlebot`, the `x-robots-tag` header, `canonical` and the robots rule. If the page is `noindex`, canonicalized to another URL or blocked, a finding about its title, content, speed or links is moot: drop it, unless the noindex or canonical is itself the finding.
4. **Intent.** A `noindex`, canonical or robots block is a bug only if the owner wants the page in search. Pages that look intentional (cart, checkout, account, internal search, thank-you, filters, staging) or are covered by `Rules` in `context.md` are not findings. If intent is unclear, keep the finding as `needs check` and write the question for the owner.
5. **Rule.** Each finding must rest on a Google or Bing documented rule, a measured result, or a labeled convention. Drop findings that rest on keyword density, meta keywords, exact-match counts, a fixed word count, or "more than one H1" presented as a ranking penalty.
6. **Directness.** Downgrade to `needs check` and state what would confirm it when the evidence is:
   - inferred from the page being absent in search results;
   - read from a markdown or reader-mode conversion of the page;
   - a third-party score with no fetched cause;
   - a lab speed score with no field data;
   - a sample extended to the whole site without a count.
7. **Absence.** A claim that something is missing ("no canonical", "no hreflang") needs a fetch that shows the field empty. If the report only says it was not seen, move it to **Not checked**.
8. **Severity.** Re-score against the scale in [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md): severity follows traffic impact, not ease of fix. Change a severity only with a stated reason, and list the change.
9. **Fix.** Each kept finding must end in a change someone can apply (exact title, rule, tag). If it does not, ask the original skill for it or cut the finding.
10. Merge duplicates: two findings with the same cause and the same fix become one with a combined URL list.
11. Rebuild **Do first** from the kept findings only, at most 5.

## Output

The cleaned report in the original shape, titled `Verified: <original title>`, followed by:

```markdown
## Changes made in review
- [high -> medium] <finding>: <reason>
- [confirmed -> needs check] <finding>: <what would confirm it>

## Dropped findings
| Finding | Reason | Re-fetched evidence |
|---|---|---|
| Title missing on /p/blue-mug | does not reproduce | `title`: "Blue Mug \| Example", 2026-12-08 |
| Thin content on /search?q=a | page is noindex, intentional per context.md Rules | `meta_robots`: "noindex" |
```

Save to `.seo/reports/verify-findings-<YYYY-MM-DD>.md`. State the counts: findings in, kept, downgraded, dropped.

## Checks before reporting

- Each kept finding has a fetch dated today, with URL, status and snippet.
- No kept finding is on a noindex, canonicalized or robots-blocked URL unless that is the finding.
- Every dropped finding has a reason and the value that contradicted it.
- No count in the cleaned report was copied from the original; each was recomputed or removed.
- Findings that could not be fetched are under **Not checked**, not under dropped.

## Do not

- Do not soften a finding that failed; drop it.
- Do not add new findings. If the review reveals one, list it as a suggestion for a new run.
- Do not trust the original report's numbers or quotes.
- Do not decide intent for the owner; ask when it is unclear.
