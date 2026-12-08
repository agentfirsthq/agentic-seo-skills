---
name: site-context
description: Interviews the owner and inspects the live site to write .seo/context.md (site, product, audience, money pages, competitors, languages, stack, budget, rules) so every other SEO skill starts from confirmed facts. Use when the user asks to set up SEO context, onboard a site, "tell the agent about my site", or when a skill reports that .seo/context.md is missing.
license: MIT
metadata:
  version: "1.0"
---

# Site context

Builds the one file every other skill reads: `.seo/context.md`. The agent inspects the site first, proposes values with the evidence behind them, and asks the owner only for what a fetch cannot show. The owner gets a confirmed context file and a list of values that stay unknown.

## Inputs

- The site URL. Ask once if the user has not given it.
- An existing `.seo/context.md`, if any. Keep confirmed values; ask only about what looks changed.
- The owner, for: product, audience, competitors, paid data budget, AI engines to check, rules.

## Data

- Home page raw HTML: `python3 scripts/seo_fetch.py page <url> --text`.
- Robots and AI crawler rules: `python3 scripts/seo_fetch.py robots <origin>`.
- Sitemap URLs: `python3 scripts/seo_fetch.py sitemap <sitemap-url> --limit 5000`.
- Response headers and raw HTML for stack signals: `curl -sIL <url>` and `curl -sL <url>`.

All free. Nothing here needs a key.

## Steps

1. Read `.seo/context.md` if it exists. List which keys are filled and which are missing.
2. Fetch the home page. Record `final_url` and `redirect_chain`: the canonical origin is the final one (`https://` or `http://`, `www` or bare). If the user gave a different form, say so and use the final origin as **Site**.
3. Read `title`, `meta_description`, `h1` text from `headings`, `lang`, `hreflang` and `jsonld` types. Draft **Product** in one sentence from them and mark it as inferred.
4. Detect the stack and quote the signal for each guess:
   - headers: `server`, `x-powered-by`, `x-vercel-id` (Vercel), `x-nf-request-id` (Netlify), `cf-ray` (Cloudflare);
   - HTML: `<meta name="generator"`, paths such as `/wp-content/`, `/_next/`, `/_astro/`, `cdn.shopify.com`, `__NUXT__`.
   A signal is a hint, not proof. Ask the owner to confirm the framework or CMS, the host and how a change is deployed. Deploy path is the one thing a fetch cannot show.
5. Run `robots`. Record the `Sitemap:` lines, whether `Googlebot` and `Bingbot` may fetch `/`, and the AI crawlers that are blocked. If `robots` shows no sitemap, try `/sitemap.xml` and `/sitemap_index.xml`.
6. Count sitemap URLs by first path segment, with code and not by eye. Sections with the most URLs are the site's templates (blog, products, docs):
   ```bash
   python3 scripts/seo_fetch.py sitemap <sitemap-url> | python3 -c "import sys,json,collections,urllib.parse as u; d=json.load(sys.stdin); print(d['url_count']); print(collections.Counter((u.urlparse(x['url']).path.split('/')[1:2] or [''])[0] for x in d['urls']).most_common(15))"
   ```
7. Propose money pages. Candidates: home-page links whose text or path says pricing, plans, signup, trial, demo, contact, buy, book, checkout; pages with `Product` or `Offer` JSON-LD; the largest sitemap sections. Show at most 8 with the reason for each. The owner confirms, removes or adds.
8. Languages and regions: `lang`, `hreflang` entries, `content-language` header, sitemap sections named like `/de/`. Confirm with the owner.
9. Ask the owner, in one message, for what is still unknown: audience (who searches for this), competitors (3 to 5 domains), paid data budget (default `none`), AI engines to check (default `none`), rules. For **Rules** offer defaults: "may change alone: nothing; ask before: any site file; never touch: checkout, auth, payment pages". The owner edits them.
10. Write `.seo/context.md` with the keys from [workspace.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/workspace.md), then an `## Evidence` section: one line per detected value with the command and date. Show the file and ask the owner to confirm before saving.

## Output

The file `.seo/context.md` in this shape:

```markdown
# Site context

- **Site:** https://example.com
- **Product:** ...
- **Audience:** ...
- **Money pages:** /pricing, /signup
- **Competitors:** ...
- **Languages and regions:** ...
- **Stack:** ...
- **Paid data budget:** none
- **AI engines to check:** none
- **Rules:** ...

## Evidence
- Site: redirect chain http://example.com -> https://example.com, fetched 2026-12-08
- Stack: `server: cloudflare`, `/_next/` in HTML (owner confirmed: no)
```

After saving, reply with the file path, the keys still `unknown`, and which skill to run next (`seo-audit` for a whole site, `page-audit` for one URL).

## Checks before reporting

- Every detected value has an evidence line with the command that produced it.
- Every inferred value (product, audience, money pages) was shown to the owner and confirmed or edited.
- Money pages exist: each returned status 200 in a fetch.
- The file holds no key, password, token or login. If the owner pastes one, do not write it; name the environment variable instead (`CRUX_API_KEY`, `DATAFORSEO_LOGIN`).
- A context key with no answer is written as `unknown`, not guessed.

## Do not

- Do not store secrets in `.seo/`, even if the owner offers them.
- Do not name a framework or CMS from a single signal without saying it is a guess.
- Do not pick competitors from search results without the owner's confirmation.
- Do not write rules the owner did not approve; an agent may change nothing by default.
- Do not edit site files. This skill writes only `.seo/context.md`.
