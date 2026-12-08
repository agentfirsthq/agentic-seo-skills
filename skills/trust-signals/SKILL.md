---
name: trust-signals
description: Checks a site for the visible trust signals Google's helpfulness guidance asks about: named authors with bios, about and contact pages, cited sources, dates, editorial policy, and reviews. Evidence comes from fetched pages and the result is a list of fixes. Use when the user asks about E-E-A-T, trust, credibility or authority signals, wants to know whether the site looks trustworthy to readers and quality raters, or asks what to add to author and about pages.
license: MIT
metadata:
  version: "1.0"
---

# Trust signals

Looks at what a reader, and a search quality rater, can see on the site that shows who is behind it and why to believe it. The owner gets a list of missing or weak signals, each with the page it was judged on and the exact change to make.

E-E-A-T (experience, expertise, authoritativeness, trust) is a concept from Google's quality rater guidelines and its [guidance on creating helpful content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content). It is not a ranking factor and has no score; a page cannot be "E-E-A-T 7 out of 10". This skill reports which signals are present, and does not rate the site.

## Inputs

- The site URL and its type: publisher, product site, local business, online shop, health or finance (topics where Google says trust matters most, "your money or your life").
- The 3 to 5 pages that matter: home page, one or two articles, a money page, the about page if it exists.
- `.seo/context.md` for audience, money pages and what the agent may change.

## Data

- Pages: `python3 scripts/seo_fetch.py page <url> --text > .seo/crawl/trust-signals-<host>-<YYYY-MM-DD>/<n>.json` for each page above. Free.
- The footer and header links that the script collects, to find about, contact, policy and author pages; fetch each of them the same way and add to the folder.
- The agent's web search for the brand name and each author's name: do independent sources describe the site or person? A sample.
- No paid data.

## Steps

1. Fetch the pages and run `python3 scripts/trust_scan.py .seo/crawl/trust-signals-<host>-<YYYY-MM-DD>`. It reports, for each page and for the articles together: author in JSON-LD or byline, author links, dates in JSON-LD and in text, external links, contact details in text, Organization `sameAs`, review markup, and which of about, contact, privacy, terms, editorial policy, authors and reviews pages are linked.
2. Fetch every trust page the script found (about, contact, privacy, terms, editorial policy, author pages) and confirm status 200. A link to a page that returns 404 is a finding.
3. **Who is behind the site.** The about page names the company or person, says what they do and for whom, and gives verifiable detail (location, registration where it applies, team, history). Contact: an email, a form or an address that works; on shops and local businesses, a business address and phone. Missing about or contact on a money site is `high`.
4. **Authors.** Each article shows a named author with a link to a bio page. The bio states real experience that fits the topic (job, projects, credentials that can be verified), links to profiles elsewhere, and lists their articles. An unnamed or invented author is worse than none: do not suggest adding a person or credentials the owner cannot back up. For health, finance and legal topics, name who reviewed the content and their qualification.
5. **Sources.** Articles that make factual claims link to primary sources (studies, documentation, official data). Count external links per article from the script; zero on a claim-heavy article is `medium`. Spot-check 3 links: they resolve and support the sentence.
6. **Dates.** Visible published and updated dates; `datePublished` and `dateModified` in JSON-LD that match the visible ones. Dates that are never updated on pages with changing facts (prices, rules) are `medium`.
7. **Editorial policy and corrections.** A page that says how content is made, tested or reviewed, how errors are corrected, and how the site earns money (ads, affiliate links, sponsored content) with disclosure near the content it affects. Missing is `low` for a product site, `medium` for a publisher or review site.
8. **Reviews and proof.** Customer reviews, case studies and testimonials are real, attributed and dated, and link to a verifiable source where possible. Review markup is on pages that really show the reviews; self-written ratings marked up as Review or AggregateRating risk a manual action, so flag them as `high`. See [Google's review snippet docs](https://developers.google.com/search/docs/appearance/structured-data/review-snippet).
9. **Technical trust.** HTTPS on every fetched page, privacy and terms pages linked from the footer, no intrusive interstitials seen in the rendered page if rendered.
10. **Reputation.** Report what independent search results say about the brand and authors: profiles, mentions, reviews on third-party sites. Only describe what the search showed; never claim "authority".
11. Rank findings by severity ([report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md)) and by how close the page is to a money action or a sensitive topic. Each finding ends in an applicable change: the sentence for the about page, the fields of the author bio, the JSON-LD `author` block.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Trust signals: <site>, <date>`. Each finding names the page, the script field or quote it was judged on, and the fix. Add a table "Signals present" for the pages checked (author, bio link, dates, sources, about, contact, policy, reviews) with found, not found or not checked. Save it to `.seo/reports/trust-signals-<YYYY-MM-DD>.md`.

## Checks before reporting

- Each "missing" is checked on the page itself and, where the script cannot see it, on the rendered page; not found on a client-rendered page is `not checked`, not a finding.
- The script's link list is capped at 200 per page, internal first; external link counts say so when the cap was hit.
- No finding says the site "lacks E-E-A-T" or gives a score.
- No recommended fix depends on facts the owner has not confirmed (credentials, awards, years in business).
- Every fix is something the owner can do truthfully.

## Do not

- Do not invent authors, credentials, reviews, awards, press mentions or "as seen in" logos.
- Do not recommend marking up reviews the site does not display or wrote itself.
- Do not claim a signal causes higher rankings; Google describes these as qualities its systems aim to reward, not a switch to flip.
- Do not stuff the site with pages (a dozen policy pages, fake team pages) to look legitimate.
