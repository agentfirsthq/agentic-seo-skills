![Agentic SEO Skills: 30 SEO and AI search skills for Claude Code, Codex, Cursor and Gemini CLI. An seo-audit run with findings, Core Web Vitals and AI visibility](docs/cover.webp)

# Agentic SEO Skills

**Open-source SEO and AI search (GEO / AEO) skills for Claude Code, Codex, Cursor, Gemini CLI and any agent that reads `SKILL.md`.**

30 skills for technical SEO audits, on-page fixes, content, schema markup, Core Web Vitals, llms.txt and AI crawler access, and visibility in ChatGPT, Claude, Perplexity and Gemini answers. Each skill does one job, fetches its evidence before it judges, and ends in a fix you can apply: the exact title, the redirect rule, the JSON-LD block, the paragraph and anchor for a link.

[![validate](https://github.com/agentfirsthq/agentic-seo-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/agentfirsthq/agentic-seo-skills/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Website: [seoagentmcp.com/skills](https://seoagentmcp.com/skills/), with all 30 skills by group, a sample audit report and the install commands.

The skills use the open [Agent Skills](https://agentskills.io/specification) format.

They need nothing but the site. Free data first: the site's own HTML, robots.txt, sitemaps, PageSpeed and CrUX, the agent's web search, answers collected from AI engines. DataForSEO and AI engine API keys are optional.

## Install

Any agent, with [skills.sh](https://skills.sh):

```bash
npx skills add agentfirsthq/agentic-seo-skills
```

Claude Code, as a plugin marketplace:

```bash
/plugin marketplace add agentfirsthq/agentic-seo-skills
/plugin install agentic-seo@agentic-seo-skills
```

Or copy a skill folder from `skills/` into your agent's skills directory.

Skills that read HTML run `scripts/seo_fetch.py`, which needs Python 3.9+ and no packages.

## Start here

1. Run **site-context** once. It writes `.seo/context.md`, which every other skill reads.
2. Run **seo-audit** for the whole site, or **page-audit** for one URL.
3. Run **ai-visibility** to see whether ChatGPT, Claude, Perplexity and Gemini mention you for your buyers' questions.

Reports land in `.seo/reports/`. See [docs/workspace.md](docs/workspace.md).

## Skills

### Foundation

| Skill | What it does |
|---|---|
| [site-context](skills/site-context/) | Product, audience, competitors, money pages and languages, written once to `.seo/context.md` |
| [verify-findings](skills/verify-findings/) | Reviewer pass: re-fetches the evidence for each finding and drops what it cannot confirm |
| [seo-audit](skills/seo-audit/) | Runs the technical, on-page and AI-access checks, merges them and ranks the few changes most likely to grow traffic |

### Technical

| Skill | What it does |
|---|---|
| [crawl-index](skills/crawl-index/) | Status codes, redirect chains, canonicals, noindex, duplicates, orphan URLs against the sitemap |
| [rendering](skills/rendering/) | Server- or client-rendered, measured from raw vs rendered text; what crawlers and AI bots see |
| [robots-sitemap](skills/robots-sitemap/) | Validates and writes robots.txt and XML sitemaps |
| [page-speed](skills/page-speed/) | Core Web Vitals from CrUX and PageSpeed, with the cause per page type |
| [hreflang](skills/hreflang/) | Language and region tags, return links, x-default |
| [site-migration](skills/site-migration/) | Domain or URL change: redirect map, launch checks, post-launch monitoring |
| [pre-launch](skills/pre-launch/) | Checklist before a site or page goes live |

### On-page

| Skill | What it does |
|---|---|
| [page-audit](skills/page-audit/) | One URL: status, robots, canonical, title, headings, schema, links, images; fixes with evidence |
| [title-meta](skills/title-meta/) | Titles and meta descriptions for one page or a batch |
| [schema](skills/schema/) | JSON-LD by page type, generated from the page and validated |
| [images](skills/images/) | Alt text, size, format, dimensions, lazy loading, image sitemap |
| [internal-links](skills/internal-links/) | Link suggestions with source sentence, anchor and target; orphan pages |
| [site-architecture](skills/site-architecture/) | URL structure, hubs, click depth, navigation, breadcrumbs |

### Content

| Skill | What it does |
|---|---|
| [keyword-research](skills/keyword-research/) | Seed topics to a keyword list with intent; volumes through DataForSEO when a key is set |
| [keyword-map](skills/keyword-map/) | Clusters keywords to pages; finds overlaps and pages to create |
| [content-brief](skills/content-brief/) | Brief from the live results: intent, questions, sections, entities |
| [content-writer](skills/content-writer/) | Writes or rewrites a page from a brief, answer first |
| [content-refresh](skills/content-refresh/) | Updates an old page against what ranks now |
| [competitor-gap](skills/competitor-gap/) | Topics and page types competitors publish that the site lacks, ranked by how many competitors cover them |
| [comparison-pages](skills/comparison-pages/) | Fair "X vs Y" and "alternatives to X" pages |
| [programmatic-pages](skills/programmatic-pages/) | Template, data source and quality bar for pages at scale |
| [trust-signals](skills/trust-signals/) | Authors, about page, sources, dates, contact details |

### AI search

| Skill | What it does |
|---|---|
| [ai-crawler-access](skills/ai-crawler-access/) | robots.txt, headers and meta per AI bot; llms.txt; markdown alternates |
| [citability](skills/citability/) | Passages a model can quote: answer-first blocks, facts, entities |
| [ai-visibility](skills/ai-visibility/) | Asks ChatGPT, Claude, Perplexity and Gemini your buyers' questions; mention, citation and recommendation share over time |
| [brand-entity](skills/brand-entity/) | One consistent entity across the site, `sameAs`, Wikidata, profiles |

### Off-page

| Skill | What it does |
|---|---|
| [link-earning](skills/link-earning/) | Unlinked mentions, resource pages, linkable assets, outreach drafts; no link buying |

## How the skills work

Every skill follows the same [design rules](docs/design-rules.md):

- No finding without a fetched source; anything not fetched goes under **Not checked**.
- Head tags and JSON-LD are read from raw HTML; rendering is measured, not guessed from the framework.
- Scores, counts and deltas come from a script or a tool, not from the model.

## Docs

- [Agentic SEO Skills on seoagentmcp.com](https://seoagentmcp.com/skills/): every skill, a sample audit report, data sources
- [Design rules](docs/design-rules.md) and the [lessons](docs/lessons.md) behind them
- [Report format](docs/report-format.md)
- [The `.seo/` workspace](docs/workspace.md)
- [Data sources](docs/data-sources.md): free and paid
- [Writing a skill](docs/authoring.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Wrong findings are the most useful bug reports.

## License

[MIT](LICENSE)
