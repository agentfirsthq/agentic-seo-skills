---
name: schema
description: Generates and validates JSON-LD structured data by page type (Organization, WebSite, Article or BlogPosting, Product with Offer, BreadcrumbList, SoftwareApplication, LocalBusiness, FAQPage status) and checks existing markup from the raw HTML. Use when the user asks to add, fix, check or generate schema, JSON-LD, structured data or rich results markup, or asks why a rich result does not show.
license: MIT
metadata:
  version: "1.0"
---

# Schema (JSON-LD)

Checks the structured data a page already ships in its raw HTML, then writes the blocks that fit the page type. The owner gets ready-to-paste JSON-LD, a list of problems in the existing markup, and a link to confirm each block in Google's tool.

## Inputs

- One or more URLs, or a page type and the facts for a page that does not exist yet.
- Site facts from `.seo/context.md`: brand name, logo URL, profile URLs, contact, address for a local business. Ask for what is missing; never invent a phone number, address, rating or price.
- The page itself: markup must describe content that is visible on the page.

## Data

- Existing markup: `python3 scripts/seo_fetch.py page <url> > page.json`. Read the `jsonld` field of the raw HTML. Do not read it from a markdown or reader-mode copy, which drops `<head>`.
- Validation: `python3 scripts/validate_jsonld.py page.json`. It prints one JSON line per issue (`error`, `warn`, `info`) against the properties Google documents.
- Manual confirmation by the owner: [Rich Results Test](https://search.google.com/test/rich-results) for Google rich results and [validator.schema.org](https://validator.schema.org/) for plain schema.org syntax.
- Current Google rules: the [search gallery](https://developers.google.com/search/docs/appearance/structured-data/search-gallery). Open it before recommending a type; Google removes features over time.

All free.

## Steps

1. Fetch each page. If `jsonld` is empty and `empty_shell_suspect` is `true`, the markup may be injected by JavaScript: say so, render the page and read the rendered markup, and note that Google reads rendered markup but many other fetchers read raw HTML only.
2. Run `validate_jsonld.py`. Every `error` is a finding; every `warn` is a finding only if it affects a rich result the page is eligible for.
3. Pick types from the page, not from a wish list:
   - home page: `Organization` (name, url, logo, `sameAs` to real profiles) and `WebSite` (name, url). Google asks for Organization markup on the home page or one page that describes the organization ([docs](https://developers.google.com/search/docs/appearance/structured-data/organization));
   - blog post or guide: `BlogPosting` or `Article` with headline, image, author as a `Person` object with name and url, `datePublished` and `dateModified` in ISO 8601 with a timezone ([docs](https://developers.google.com/search/docs/appearance/structured-data/article));
   - product page: `Product` with `name`, `image` and an `Offer` carrying a numeric `price` and `priceCurrency`; add `availability`. Ratings only if real reviews are visible on the page ([merchant listings](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing), [product snippets](https://developers.google.com/search/docs/appearance/structured-data/product-snippet));
   - any page below the home page: `BreadcrumbList` with `position` 1..n, `name`, and `item` on every entry except the last ([docs](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb));
   - software product: `SoftwareApplication` (or `WebApplication`, `MobileApplication`) with `name`, `offers.price` (`0` if free) and one of `aggregateRating` or `review` ([docs](https://developers.google.com/search/docs/appearance/structured-data/software-app)). Without a real rating or review the page is not eligible; still add `applicationCategory` and `operatingSystem` as plain description;
   - business with a physical location: `LocalBusiness` or a subtype with `name` and `address`; add opening hours and phone only if shown on the page ([docs](https://developers.google.com/search/docs/appearance/structured-data/local-business)). Skip it for online-only sites.
4. `FAQPage`: Google's updates page records that FAQ rich results no longer appear in Google Search (from 7 May 2026). Check [Google Search updates](https://developers.google.com/search/updates) again before recommending it. Do not add FAQ markup for Google; leave existing valid FAQ markup alone unless asked to remove it. FAQ blocks stay useful as visible on-page answers.
5. Write each block as JSON-LD with `"@context": "https://schema.org"`. Use one `<script type="application/ld+json">` per page with a `@graph` array, or one block per type; both are valid. Use absolute URLs. Reuse one `@id` for the organization so other nodes can point at it.
6. Fill only properties you can source from the page or `.seo/context.md`. Leave out a property rather than guess.
7. Validate the new blocks: write them into a file shaped like `{"jsonld": [{"valid_json": true, "data": {...}}]}` and run `validate_jsonld.py` on it. Zero `error` lines is the bar.
8. Give the owner the Rich Results Test link and the exact URL or code snippet to paste. State that the tool, not this skill, is the confirmation for Google eligibility.

## Output

For existing markup, the findings list from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md). For new markup, the artifact first: one fenced `json` block per page with the `<script>` wrapper and the file or template where it goes, then the findings, **Not checked** and **Data used**. Save to `.seo/reports/schema-<YYYY-MM-DD>.md`.

## Checks before reporting

- Each block parses as JSON and `validate_jsonld.py` returns no `error`.
- Every value in the markup is visible on the page (name, price, rating, author, dates). Markup that describes content the page does not show is a Google guideline violation.
- Prices are plain numbers (`19.99`), not `$19.99`; dates are ISO 8601.
- The type was checked against the current search gallery on the report date.
- Rich result claims say "eligible", never "will show": Google does not guarantee display.

## Do not

- Do not add `aggregateRating`, `review`, `price` or an address that the page does not show.
- Do not add schema to chase AI citations. Google states structured data is not required for its generative AI features ([AI features](https://developers.google.com/search/docs/appearance/ai-features)); other AI vendors have not documented using it for citations.
- Do not copy one page's markup onto others without changing the facts.
- Do not mark up content hidden from users.
