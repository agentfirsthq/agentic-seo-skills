# Writing a skill

A skill is a folder under `skills/` with a `SKILL.md` and, when it needs them, `scripts/` and `references/`. The format is the open [Agent Skills](https://agentskills.io/specification) format, so the same folder works in Claude Code, Codex, Cursor, Gemini CLI and other agents that read `SKILL.md`.

## Folder

```
skills/page-audit/
  SKILL.md                 instructions, under 500 lines
  scripts/seo_fetch.py     identical copy of scripts/seo_fetch.py, written by scripts/sync.py
  references/checks.md     long tables the agent opens only when needed
```

Paths inside `SKILL.md` are relative to the skill folder.

## Frontmatter

```yaml
---
name: page-audit
description: Audits one URL for on-page SEO from its raw HTML (title, meta, headings, canonical, robots, schema, links, images) and returns fixes with evidence. Use when the user asks to check, audit or improve a single page, or asks why one page does not rank.
license: MIT
metadata:
  version: "1.0"
---
```

- `name`: lowercase letters, digits and hyphens, the same as the folder name.
- `description`: what the skill does, then `Use when …` with the phrases a user would type. Plain text, at most 1024 characters, no `<` or `>`.

## Body

Use these sections, in this order. Leave out a section only if it would be empty.

```markdown
# <Title>

<One paragraph: what the skill does and what the owner gets at the end.>

## Inputs
What the skill needs and where it gets it: `.seo/context.md`, a URL, a CSV. What to ask when it is missing.

## Data
Each source, the exact command or tool call, and whether it is paid.

## Steps
Numbered. Each step says what to run, what to read in the output, and when to stop.

## Output
The exact report or artifact shape, following docs/report-format.md.

## Checks before reporting
The verification list for this skill: what to re-fetch, what false positives to rule out.

## Do not
Mistakes specific to this skill.
```

## Style

- Imperative, concrete, short. "Run `python3 scripts/seo_fetch.py page <url>`", not "you may want to fetch the page".
- Give thresholds as numbers with their source, and say when a threshold is a convention rather than a rule from Google or Bing.
- Name Google or Bing documentation when a rule comes from it; do not invent rules.
- No marketing language, no emojis, no history of the skill.

## Shared script

`scripts/seo_fetch.py` is the one canonical copy. A skill that uses it mentions `scripts/seo_fetch.py` in its `SKILL.md`; `python3 scripts/sync.py` copies the script into that skill, and CI fails if a copy drifts.

## Check

```bash
python3 scripts/sync.py
python3 scripts/validate.py
```

Then run the skill on two real sites, one server-rendered and one client-rendered, and confirm every finding by hand once.
