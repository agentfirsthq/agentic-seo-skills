---
name: link-earning
description: Finds honest link opportunities for a site (unlinked brand mentions, resource and roundup pages in the niche, linkable assets the site could publish, broken outbound links on relevant pages that its content could replace) and drafts outreach emails for the owner to send personally. Use when the user asks how to get backlinks, build links, do link outreach, find unlinked mentions or broken link opportunities, or asks what content would earn links.
license: MIT
metadata:
  version: "1.0"
---

# Link earning

Finds places where a link to the site is justified because the site has something the linking page needs, and drafts the message. The owner gets a short opportunity list with evidence per row and email drafts they send themselves.

Google treats links that exist to manipulate ranking as link spam: buying or selling links, excessive link exchanges, automated link creation ([spam policies](https://developers.google.com/search/docs/essentials/spam-policies)). This skill proposes none of those and does not send anything. A link is something another site chooses to give; the work here is finding who has reason to, and making the ask easy.

## Inputs

- The site, its best pages, and what it offers that others cite or need (data, tools, guides, a product). From `.seo/context.md`; ask if missing.
- Brand names and spellings, and known competitors.
- Whether the owner has time for outreach: each draft takes a person-hour to personalize and send.

## Data

- Search results through the agent's web search. No paid link index is needed; if the owner has an export from one, treat it as input, not as a requirement.
- Current links to the site, if the owner supplies a Search Console Links export (Search Console, Links, Export external links).
- Page facts: `python3 scripts/seo_fetch.py page <url> --text`.
- Outbound link health on a candidate page: `python3 scripts/link_status.py <page-url> --limit 60 --delay 0.5`. It lists external links with status. `dead` means 404, 410 or a DNS failure; `inconclusive` means 401, 403, 429, 999 or a server error, which must be checked by hand.

## Steps

1. **Baseline.** If a Search Console export exists, list the linking domains and the top linked pages. State the count; it is the starting point, not a target.
2. **Unlinked mentions.** Search for the brand name and product name in quotes, excluding the site itself. For each result that names the brand without linking, fetch it with `seo_fetch.py page` and confirm the mention is in the text and no link to the site exists. Record URL, the quoted sentence, and the contact route (author, editor, site contact page). These are the warmest requests: the writer already knows the brand.
3. **Resource and roundup pages.** Search for the niche's lists ("best <topic> resources", "<topic> tools", "<topic> newsletters", "state of <topic>"). Keep pages that are maintained (dated within about two years), editorially curated, and where the site fits on merit. Skip pages that sell placement, are stuffed with unrelated links, or list a site only for payment.
4. **Linkable assets.** Look at what pages that earn links in this niche contain: original data or surveys, free tools and calculators, definitive guides, templates, glossaries, a study of the owner's own product data. Propose 3 to 5 assets the owner could make from material they truly hold. Each states the audience that would cite it and three example pages that cite comparable assets (search evidence, with URLs).
5. **Broken-link opportunities.** For relevant resource pages found in step 3, run `link_status.py`. For each `dead` link, open the URL by hand to confirm it fails, then check whether a site page covers the same topic. Offer the site's page only if it replaces what the dead link used to say; if not, drop the row. Confirm through the Wayback Machine what the dead page was about before writing.
6. **Qualify.** Drop any opportunity that fails these: the linking page is relevant to the site's topic, would be useful to its readers, and does not exist to sell links. Rank by fit, then by the page's apparent audience. Do not rank by a third-party authority score.
7. **Draft outreach.** For the top 5 to 10 rows write one email each, from the owner, to a named person where the page names one. Shape: one sentence on what specifically you liked or noticed on their page; the issue or gap (unlinked mention, dead link, missing resource); the one page you suggest, with why it helps their readers; no pressure, no sequence of follow-ups. Under 120 words. Plain subject line. Each draft is different; templated mass mail is not outreach.
8. **Hand off.** Present drafts for the owner to edit and send from their own address. Nothing is sent by the agent: no email tool, no form submission, no comment posting.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Link earning: <site>, <date>`. First the opportunity table: `type | page URL | evidence (quote or dead link) | contact route | ask`. Then 3 to 5 linkable-asset proposals, then the drafts under each row. Save to `.seo/reports/link-earning-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every unlinked mention was fetched and confirmed to have no link to the site, with the sentence quoted.
- Every dead link was opened by hand and `link_status.py` output is cited; `inconclusive` links are not reported as dead.
- Each draft names a specific thing on the recipient's page and does not contain a claim the owner cannot support.
- No row involves payment, a swap of links, a guest post written to carry a link, or a site that sells placement.
- The report says links take weeks to arrive and may not, and gives no expected count.

## Do not

- Do not buy, sell, trade or swap links, join link exchanges or blog networks, or use private blog networks.
- Do not send email, submit forms, post comments or create profiles; drafts are for the owner to send.
- Do not use expired-domain, directory-spam or automated comment tactics.
- Do not offer discounts, free products or money for a link.
- Do not recommend a paid backlink tool or a paid outreach service.
- Do not contact someone who has asked not to be contacted.
- Do not present a link count or an authority score as the goal; relevance of the linking page is the test.
