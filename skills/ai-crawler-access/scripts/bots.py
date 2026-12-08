#!/usr/bin/env python3
"""AI crawler access helpers. Needs scripts/seo_fetch.py next to it.

  bots.py table robots.json [--policy keep|search-only|open]   classify each bot, print a decision table and a robots.txt snippet
  bots.py probe <url>                                         fetch one URL as each bot user agent and compare status and size
  bots.py llms <origin> [--check-links 10]                    fetch /llms.txt and check it against the llmstxt.org layout

robots.json is the output of `python3 scripts/seo_fetch.py robots <origin>`.
"""

import argparse
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_fetch import follow, http_get, page  # noqa: E402

# kind: training | search | user-fetch | mixed | token. Source: each vendor's own bot page (see SKILL.md).
BOTS = {
    "GPTBot": ("training", "OpenAI"),
    "OAI-SearchBot": ("search", "OpenAI"),
    "ChatGPT-User": ("user-fetch", "OpenAI"),
    "ClaudeBot": ("training", "Anthropic"),
    "Claude-SearchBot": ("search", "Anthropic"),
    "Claude-User": ("user-fetch", "Anthropic"),
    "PerplexityBot": ("search", "Perplexity"),
    "Perplexity-User": ("user-fetch", "Perplexity"),
    "Google-Extended": ("token", "Google"),
    "Applebot-Extended": ("token", "Apple"),
    "Bytespider": ("training", "ByteDance"),
    "CCBot": ("training", "Common Crawl"),
    "meta-externalagent": ("mixed", "Meta"),
    "Amazonbot": ("mixed", "Amazon"),
    "DuckAssistBot": ("user-fetch", "DuckDuckGo"),
    "MistralAI-User": ("user-fetch", "Mistral"),
}
PROBE_UA = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.4; +https://openai.com/gptbot",
    "OAI-SearchBot": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36; compatible; OAI-SearchBot/1.4; +https://openai.com/searchbot",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "PerplexityBot": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Perplexity-User": "Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "Claude-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +Claude-SearchBot@anthropic.com)",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
    "Amazonbot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot) Chrome/119.0.6045.214 Safari/537.36",
    "CCBot": "CCBot/2.0 (https://commoncrawl.org/faq/)",
}
KEEP_OPEN = {"search", "user-fetch"}


def table(a):
    data = json.load(open(a.robots))
    rules = data.get("rules", {})
    rows, snippet = [], []
    for bot, (kind, vendor) in BOTS.items():
        allowed = rules.get(bot, {}).get("/")
        if a.policy == "keep":
            want = allowed
        elif a.policy == "open":
            want = True
        else:
            want = kind in KEEP_OPEN
        rows.append({"bot": bot, "vendor": vendor, "kind": kind, "allowed_now": allowed, "target": want,
                     "change": "" if allowed == want or allowed is None else ("allow" if want else "block")})
        if a.policy != "keep" and want is False:
            snippet.append(f"User-agent: {bot}\nDisallow: /\n")
    width = max(len(r["bot"]) for r in rows)
    print(f"{'bot'.ljust(width)}  {'kind':10} {'allowed now':11} target  change")
    for r in rows:
        print(f"{r['bot'].ljust(width)}  {r['kind']:10} {str(r['allowed_now']):11} {str(r['target']):6}  {r['change']}")
    print(f"\nrobots.txt status {data.get('status')}; llms.txt status {data.get('llms_txt_status')}; "
          f"Content-Signal lines: {data.get('content_signal') or 'none'}")
    if snippet:
        print("\n# robots.txt groups for the chosen policy\n" + "\n".join(snippet))


def probe(a):
    base = page(a.url, "browser")
    print(f"{'user agent'.ljust(18)} status  html_bytes  words  title")
    results = {}
    for name, ua in {"browser": "browser", **PROBE_UA}.items():
        r = page(a.url, ua)
        results[name] = r
        print(f"{name.ljust(18)} {str(r.get('status')):6}  {r.get('html_bytes', 0):10}  {r.get('word_count', '-'):5}  {(r.get('title') or '')[:50]}")
    diffs = [n for n, r in results.items() if n != "browser" and (r.get("status") != base.get("status") or abs(r.get("html_bytes", 0) - base.get("html_bytes", 0)) > 0.3 * max(base.get("html_bytes", 1), 1))]
    print("\nDiffer from the browser fetch:", ", ".join(diffs) or "none")
    print("A block here means the user-agent string from this IP is blocked. The real bot comes from the vendor's IP ranges, which a WAF may allow; confirm in the CDN's bot logs.")


def llms(a):
    url = a.origin.rstrip("/") + "/llms.txt"
    chain, headers, body = follow(url)
    status = chain[-1]["status"]
    out = {"url": url, "status": status, "content_type": headers.get("content-type")}
    if status != 200:
        json.dump(out, sys.stdout, indent=2)
        print()
        return
    lines = [l for l in body.splitlines() if l.strip()]
    links = re.findall(r"^\s*[-*]\s+\[([^\]]+)\]\(([^)\s]+)\)(?::\s*(.*))?", body, re.M)
    out.update({
        "starts_with_h1": bool(lines) and lines[0].startswith("# "),
        "has_summary_blockquote": any(l.startswith(">") for l in lines[:4]),
        "h2_sections": len(re.findall(r"^## ", body, re.M)),
        "link_lines": len(links),
        "looks_like_html": body.lstrip().lower().startswith(("<!doctype", "<html")),
        "bytes": len(body.encode()),
    })
    broken = []
    for text, href, _ in links[: a.check_links]:
        target = urllib.parse.urljoin(url, href)
        s = follow(target)[0][-1]["status"]
        if s != 200:
            broken.append({"url": target, "status": s})
    out["links_checked"] = min(len(links), a.check_links)
    out["links_not_200"] = broken
    json.dump(out, sys.stdout, indent=2)
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("table")
    t.add_argument("robots")
    t.add_argument("--policy", choices=["keep", "search-only", "open"], default="keep")
    p = sub.add_parser("probe")
    p.add_argument("url")
    l = sub.add_parser("llms")
    l.add_argument("origin")
    l.add_argument("--check-links", type=int, default=10)
    a = ap.parse_args()
    {"table": table, "probe": probe, "llms": llms}[a.cmd](a)


if __name__ == "__main__":
    main()
