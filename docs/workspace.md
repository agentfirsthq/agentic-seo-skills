# Workspace: the `.seo/` folder

Skills share state through one folder in the working directory, so a later run can compare with an earlier one and every skill reads the same site facts.

```
.seo/
  context.md              site facts, written by site-context, read by every skill
  reports/                one report per run: <skill>-<YYYY-MM-DD>.md, with any CSV the skill produces beside it
  crawl/                  crawl output: <host>-<YYYY-MM-DD>.jsonl; other captures: <skill>-<host>-<YYYY-MM-DD>.*;
                          fetched result pages: serp-<slug>-<YYYY-MM-DD>/<position>.json
  ai-visibility/          questions.md and one answers file per run: <YYYY-MM-DD>.json
  keywords/               keyword lists, maps and gap tables: <topic>-<YYYY-MM-DD>.csv, map-*, competitor-gap-*
```

Rules:

- Create the folder on first write. Never write outside it, except when the owner asks a skill to edit site files.
- Never store API keys or passwords in `.seo/`. Keys live in environment variables.
- `.seo/` may be committed to the site's repository; it holds no secrets.
- A missing `context.md` is not an error: a skill asks the three questions it needs (site URL, main audience, money pages) and suggests running `site-context`.

## `context.md` keys

```markdown
# Site context

- **Site:** https://example.com
- **Product:** what the site sells or offers, one sentence
- **Audience:** who searches for it
- **Money pages:** /pricing, /signup, /product
- **Competitors:** competitor.com, other.com
- **Languages and regions:** en-US, de-DE
- **Stack:** framework or CMS, hosting, how a change is deployed
- **Paid data budget:** none | DataForSEO up to $N per run
- **AI engines to check:** ChatGPT, Perplexity, Gemini, Claude
- **Rules:** what an agent may change alone, what to ask about, what never to touch
```
