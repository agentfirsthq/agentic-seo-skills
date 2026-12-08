---
name: brand-entity
description: Checks that a brand is one consistent entity across its site and the web (name, logo, Organization schema with sameAs, about page facts, social and directory profiles, Wikidata and Wikipedia presence) with read-only lookups, and returns a checklist with evidence and the fixes. Use when the user asks about brand entity, knowledge panel, Organization schema, sameAs links, brand consistency across profiles, or why Google or AI engines confuse the brand with another company.
license: MIT
metadata:
  version: "1.0"
---

# Brand entity

Search engines and AI engines connect pages, profiles and mentions to a brand by name, URL and shared facts. This skill checks whether those signals agree, and lists what is inconsistent, missing or ambiguous. The owner gets a checklist where every line carries evidence, plus the exact edits to make.

Nobody outside Google can see how it builds its Knowledge Graph, and no tool can make a knowledge panel appear. Report signals as signals. Google states that structured data helps it understand a page and that it does not guarantee a feature ([Organization markup](https://developers.google.com/search/docs/appearance/structured-data/organization)).

## Inputs

- The origin, the exact brand name as the owner writes it, legal name if different, and known alternate names.
- The profile URLs the owner controls (social networks, GitHub, directories, app stores). Ask once; do not guess profile URLs.
- The about or company page path if it is not `/about`.
- `.seo/context.md` for category and competitors.

## Data

- Site and registry facts: `python3 scripts/entity_check.py <origin> --about /about --name "<Brand>"`. It collects `og:site_name`, titles, JSON-LD organization names, logos, `sameAs` URL status, and read-only Wikidata and Wikipedia search candidates. A `403`, `429` or `999` from a profile means the site blocks bots and the check is inconclusive.
- Raw HTML and JSON-LD of any page: `python3 scripts/seo_fetch.py page <url>`.
- Profile pages the owner supplied: fetch each with `seo_fetch.py page` and read the name, description and links.
- A web search for the exact brand name and for `"<Brand>" <category>`, to see which other entities share the name.

All free. Lookups are read-only.

## Steps

1. Run `entity_check.py`. Read `names_found` and `distinct_names_normalized`: one normalized name is expected; two or more is a finding that lists each source.
2. **Organization markup.** Check `organization_nodes`: one `Organization` (or a subtype) on the home page with `name`, `url`, `logo`, and `sameAs`. Google's page lists no required properties; `name`, `url`, `logo` and `sameAs` are recommended ([docs](https://developers.google.com/search/docs/appearance/structured-data/organization)). The logo must return 200 and be a crawlable image file (`logo_checks`).
3. **sameAs.** Each URL must be a real profile of this brand that links back to the site. Check `same_as_checks`: `not found` is a `high` finding (remove or fix); `inconclusive` is verified by fetching the profile by hand. Do not add `sameAs` to a profile the owner does not control.
4. **Cross-profile consistency.** For every profile, compare name spelling, description, logo, URL and category with the site. Report differences as a table `field | site | profile | fix`. Pick one canonical name and one short description and use them everywhere; the owner decides which.
5. **About page.** Open the about page. A usable one states in plain text: what the company is, who runs it, where it is based or that it is remote, when it started, how to contact it, and links to its official profiles. Quote what is present; list what is missing as a content request, never fill in facts the owner has not given.
6. **Wikidata and Wikipedia (read only).** Read `wikidata_candidates` and `wikipedia_candidates`. A candidate is a search hit, not a match: open it and compare description and official website. Report one of `found: <URL>`, `not found`, or `ambiguous: <URLs>`. Wikipedia and Wikidata have notability and sourcing rules ([Wikipedia notability](https://en.wikipedia.org/wiki/Wikipedia:Notability)). If the brand has no entry, say so and stop. Do not create entries, edit pages, or draft articles for the owner to submit; a brand without independent coverage will not qualify, and self-written entries are removed. If an entry exists and lists a wrong website or name, tell the owner and let them follow that project's process.
7. **Ambiguity.** From the web search, list other entities with the same or a similar name and how they differ. If one outranks the brand for its own name, the fixes are consistency (steps 2 to 4), a clear about page, and independent coverage, not any special markup.
8. **Knowledge panel signals.** A search for the brand name on Google shows a panel or it does not; record what was seen with the date, and say the panel is Google's decision. If a panel exists and is owned by the brand, Google documents a claim process in the panel itself; point the owner to it.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Brand entity: <brand>, <date>`. First a checklist table `check | result | evidence`, with each result one of `pass`, `fail`, `not found`, `not checked` and evidence a URL, a quoted string or script field. Then findings, then ready edits: the Organization JSON-LD with real values from the evidence, and the one-line name and description to reuse. Save to `.seo/reports/brand-entity-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every checklist row cites an observed value; rows not looked at say `not checked`.
- The JSON-LD proposed contains only facts that appear on the site or were given by the owner, and every `sameAs` URL returned 200 or was verified by hand.
- Wikidata and Wikipedia results are called candidates until opened and compared.
- No claim that a change will create or fix a knowledge panel or change an AI answer.
- Inconclusive profile checks are listed as such, not as failures.

## Do not

- Do not create, edit or request Wikipedia, Wikidata or other registry entries, and do not draft them.
- Do not create profiles, reviews or mentions to pad `sameAs`.
- Do not list a `sameAs` URL for a profile that does not belong to the brand.
- Do not use fake addresses, ratings or founder facts in markup.
- Do not promise a knowledge panel.
