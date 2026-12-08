#!/usr/bin/env python3
"""Fetch what a crawler sees: raw HTML facts, robots rules, sitemap URLs, a throttled crawl. Stdlib only.

Canonical copy lives in scripts/; skills carry identical copies (scripts/sync.py, checked in CI).
"""

import argparse
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
USER_AGENTS = {
    "browser": BROWSER_UA,
    "googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
}
AI_AGENTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
    "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "Bytespider",
    "CCBot", "meta-externalagent", "Amazonbot", "DuckAssistBot", "MistralAI-User",
]
SEARCH_AGENTS = ["Googlebot", "Bingbot"]
LIST_CAP = 200


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def http_get(url, ua="browser", max_bytes=5_000_000, timeout=20):
    """GET without auto-redirects; returns (status, headers, body_text, error)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENTS.get(ua, ua),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Encoding": "gzip",
        "Accept-Language": "en;q=0.9,*;q=0.5",
    })
    try:
        resp = _opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        resp = e
    except Exception as e:  # noqa: BLE001 - network errors are reported, not raised
        return None, {}, "", f"{type(e).__name__}: {e}"
    headers = {k.lower(): v for k, v in resp.headers.items()}
    raw = resp.read(max_bytes + 1) if resp.fp else b""
    if headers.get("content-encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    charset = resp.headers.get_content_charset() or "utf-8"
    try:
        text = raw[:max_bytes].decode(charset, "replace")
    except LookupError:
        text = raw[:max_bytes].decode("utf-8", "replace")
    return resp.status if hasattr(resp, "status") else resp.code, headers, text, None


def follow(url, ua="browser", max_hops=10):
    chain = []
    current = url
    for _ in range(max_hops):
        status, headers, body, error = http_get(current, ua)
        chain.append({"url": current, "status": status, "location": headers.get("location"), "error": error})
        if status in (301, 302, 303, 307, 308) and headers.get("location"):
            current = urllib.parse.urljoin(current, headers["location"])
            continue
        return chain, headers, body
    chain.append({"url": current, "status": None, "location": None, "error": "too many redirects"})
    return chain, {}, ""


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = True
        self.title = None
        self.meta = {}
        self.links = []
        self.head_links = []
        self.headings = []
        self.images = []
        self.jsonld_raw = []
        self.scripts = 0
        self.lang = None
        self._stack = []
        self._text = []
        self._capture = None
        self._buf = []
        self._a = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "body":
            self.in_head = False
        if tag == "meta":
            key = (a.get("name") or a.get("property") or a.get("http-equiv") or "").lower()
            if key:
                self.meta.setdefault(key, a.get("content", ""))
        elif tag == "link":
            self.head_links.append({k: a.get(k) for k in ("rel", "href", "hreflang", "type") if a.get(k)})
        elif tag == "script":
            self.scripts += 1
            if "ld+json" in a.get("type", "").lower():
                self._capture, self._buf = "jsonld", []
            else:
                self._capture = "skip"
        elif tag in ("style", "noscript", "template"):
            self._capture = "skip"
        elif tag == "title" and self.title is None:
            self._capture, self._buf = "title", []
        elif tag in ("h1", "h2", "h3"):
            self._capture, self._buf = tag, []
        elif tag == "a":
            self._a = {"href": a.get("href", ""), "rel": a.get("rel", ""), "text": []}
        elif tag == "img":
            self.images.append({"src": a.get("src", ""), "alt": a.get("alt"), "loading": a.get("loading")})

    def handle_endtag(self, tag):
        if self._capture == "jsonld" and tag == "script":
            self.jsonld_raw.append("".join(self._buf))
            self._capture = None
        elif self._capture == "skip" and tag in ("script", "style", "noscript", "template"):
            self._capture = None
        elif self._capture == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
            self._capture = None
        elif self._capture == tag and tag in ("h1", "h2", "h3"):
            self.headings.append({"level": tag, "text": " ".join("".join(self._buf).split())})
            self._capture = None
        if tag == "a" and self._a is not None:
            self._a["text"] = " ".join(" ".join(self._a["text"]).split())
            self.links.append(self._a)
            self._a = None

    def handle_data(self, data):
        if self._capture == "skip":
            return
        if self._capture in ("jsonld", "title", "h1", "h2", "h3"):
            self._buf.append(data)
        if self._capture in (None, "h1", "h2", "h3"):
            self._text.append(data)
            if self._a is not None:
                self._a["text"].append(data)

    def visible_text(self):
        return " ".join(" ".join(self._text).split())


def _jsonld_types(node, out):
    if isinstance(node, list):
        for n in node:
            _jsonld_types(n, out)
    elif isinstance(node, dict):
        t = node.get("@type")
        if t:
            out.extend(t if isinstance(t, list) else [t])
        for v in node.values():
            if isinstance(v, (dict, list)):
                _jsonld_types(v, out)


def page(url, ua="browser", with_text=False):
    chain, headers, body = follow(url, ua)
    final = chain[-1]
    result = {
        "requested_url": url,
        "final_url": final["url"],
        "status": final["status"],
        "error": final["error"],
        "redirect_chain": chain if len(chain) > 1 else [],
        "user_agent": ua,
        "headers": {k: headers[k] for k in (
            "content-type", "x-robots-tag", "link", "cache-control", "last-modified",
            "content-signal", "server", "vary", "content-language") if k in headers},
        "html_bytes": len(body.encode()),
    }
    if not body or "html" not in headers.get("content-type", "html"):
        return result
    p = _PageParser()
    p.feed(body)
    text = p.visible_text()
    jsonld = []
    for raw in p.jsonld_raw:
        try:
            data = json.loads(raw)
            types = []
            _jsonld_types(data, types)
            jsonld.append({"valid_json": True, "types": types, "data": data})
        except json.JSONDecodeError as e:
            jsonld.append({"valid_json": False, "error": str(e), "snippet": raw.strip()[:300]})
    host = urllib.parse.urlparse(final["url"]).netloc
    internal, external = [], []
    for link in p.links:
        href = link["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute = urllib.parse.urljoin(final["url"], href)
        entry = {"url": absolute, "text": link["text"], "rel": link["rel"]}
        (internal if urllib.parse.urlparse(absolute).netloc == host else external).append(entry)
    rel = lambda name: [l for l in p.head_links if name in l.get("rel", "").lower().split()]  # noqa: E731
    words = len(re.findall(r"\w+", text))
    result.update({
        "lang": p.lang,
        "title": p.title,
        "title_length": len(p.title) if p.title else 0,
        "meta_description": p.meta.get("description"),
        "meta_robots": p.meta.get("robots"),
        "meta_googlebot": p.meta.get("googlebot"),
        "canonical": [l.get("href") for l in rel("canonical")],
        "hreflang": [{"hreflang": l.get("hreflang"), "href": l.get("href")} for l in rel("alternate") if l.get("hreflang")],
        "markdown_alternate": [l.get("href") for l in rel("alternate") if "markdown" in (l.get("type") or "")],
        "open_graph": {k: v for k, v in p.meta.items() if k.startswith(("og:", "twitter:"))},
        "viewport": p.meta.get("viewport"),
        "headings": p.headings[:LIST_CAP],
        "h1_count": sum(1 for h in p.headings if h["level"] == "h1"),
        "jsonld": jsonld,
        "word_count": words,
        "script_tags": p.scripts,
        "empty_shell_suspect": words < 80 and p.scripts >= 3,
        "links_internal": len(internal),
        "links_external": len(external),
        "links": (internal + external)[:LIST_CAP],
        "images": len(p.images),
        "images_missing_alt": [i["src"] for i in p.images if i["alt"] is None][:LIST_CAP],
        "images_empty_alt": sum(1 for i in p.images if i["alt"] == ""),
    })
    if with_text:
        result["text"] = text
    return result


KNOWN = {"user-agent", "allow", "disallow", "sitemap", "crawl-delay", "host", "noindex", "content-signal"}


def parse_robots(text):
    groups, current, after_agent, issues, sitemaps = [], None, False, [], []
    for number, raw in enumerate(text.lstrip("﻿").splitlines(), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        if ":" not in line:
            issues.append({"line": number, "problem": "no colon", "text": raw.strip()})
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key not in KNOWN:
            issues.append({"line": number, "problem": "unknown directive", "text": raw.strip()})
        elif key in ("crawl-delay", "noindex", "host"):
            issues.append({"line": number, "problem": f"{key} is ignored by Google", "text": raw.strip()})
        if key == "user-agent":
            if not after_agent:
                current = {"agents": [], "rules": []}
                groups.append(current)
            current["agents"].append(value.lower())
            after_agent = True
            continue
        after_agent = False
        if key in ("allow", "disallow"):
            if current is None:
                issues.append({"line": number, "problem": "rule before any user-agent", "text": raw.strip()})
            else:
                current["rules"].append((key, value))
        elif key == "sitemap":
            sitemaps.append(value)
            if not re.match(r"https?://", value):
                issues.append({"line": number, "problem": "sitemap URL is not absolute", "text": raw.strip()})
    return groups, issues, sitemaps


def rules_for(groups, agent):
    agent = agent.lower()
    named = [a for g in groups for a in g["agents"] if a != "*" and a == agent]
    token = max(named, key=len) if named else "*"
    return token, [r for g in groups if token in g["agents"] for r in g["rules"]]


def allowed(rules, path):
    best = (-1, True)
    for kind, pattern in rules:
        if pattern and re.match(re.escape(pattern).replace(r"\*", ".*").replace(r"\$", "$"), path):
            best = max(best, (len(pattern), kind == "allow"))
    return best[1]


def robots(origin, agents=None, paths=("/",)):
    origin = origin.rstrip("/")
    chain, _, body = follow(origin + "/robots.txt", "browser")
    status = chain[-1]["status"]
    groups = parse_robots(body)[0] if status == 200 else []
    agents = agents or SEARCH_AGENTS + AI_AGENTS
    llms_status = follow(origin + "/llms.txt", "browser")[0][-1]["status"]
    unreachable = status is None or status == 429 or status >= 500
    return {
        "robots_url": origin + "/robots.txt",
        "status": status,
        "sitemaps": re.findall(r"(?im)^\s*sitemap:\s*(\S+)", body) if status == 200 else [],
        "content_signal": re.findall(r"(?im)^\s*content-signal:\s*(.+)$", body),
        "rules": {a: {p: (not unreachable) and allowed(rules_for(groups, a)[1], p) for p in paths} for a in agents},
        "llms_txt_status": llms_status,
        "note": "Google matching: longest rule wins, allow wins ties. Any 4xx except 429 means no robots.txt (everything allowed); 429, 5xx or no response is treated as disallow-all",
    }


def sitemap(url, limit=5000):
    urls, seen, queue, errors = [], set(), [url], []
    while queue and len(urls) < limit:
        current = queue.pop(0)
        if current in seen:
            continue
        seen.add(current)
        chain, _, body = follow(current, "browser")
        if chain[-1]["status"] != 200:
            errors.append({"sitemap": current, "status": chain[-1]["status"], "error": chain[-1]["error"]})
            continue
        try:
            root = ET.fromstring(body.encode())
        except ET.ParseError as e:
            errors.append({"sitemap": current, "error": f"xml: {e}"})
            continue
        for node in root:
            kind = node.tag.rsplit("}", 1)[-1]
            child = {c.tag.rsplit("}", 1)[-1]: c.text.strip() for c in node if c.text and c.text.strip()}
            if kind == "sitemap" and child.get("loc"):
                queue.append(child["loc"])
            elif kind == "url" and child.get("loc"):
                urls.append({"url": child["loc"], "lastmod": child.get("lastmod")})
    unique = list({u["url"]: u for u in urls}.values())
    return {"sitemaps_read": sorted(seen), "url_count": len(unique), "duplicates_dropped": len(urls) - len(unique),
            "errors": errors, "urls": unique[:limit]}


def crawl(start, out, limit=200, delay=1.0, ua="browser"):
    """Fetch sitemap URLs (or the start page's internal links) one by one; resumes from an existing out file."""
    done = set()
    if os.path.exists(out):
        with open(out) as f:
            done = {json.loads(line)["requested_url"] for line in f if line.strip()}
    if start.endswith(".xml"):
        targets = [u["url"] for u in sitemap(start, limit)["urls"]]
    else:
        first = page(start, ua)
        targets = [start] + [l["url"].split("#")[0] for l in first.get("links", [])
                             if urllib.parse.urlparse(l["url"]).netloc == urllib.parse.urlparse(start).netloc]
    targets = list(dict.fromkeys(targets))[:limit]
    keep = ("requested_url", "final_url", "status", "error", "redirect_chain", "title", "meta_description",
            "meta_robots", "canonical", "h1_count", "word_count", "empty_shell_suspect", "links_internal",
            "images_missing_alt", "jsonld")
    with open(out, "a") as f:
        for i, url in enumerate(targets, 1):
            if url in done:
                continue
            row = page(url, ua)
            row["jsonld"] = [j.get("types") for j in row.get("jsonld", [])]
            row["images_missing_alt"] = len(row.get("images_missing_alt", []))
            row["internal_links_out"] = [l["url"] for l in row.get("links", []) if l["url"].startswith(
                f"{urllib.parse.urlparse(url).scheme}://{urllib.parse.urlparse(url).netloc}")][:LIST_CAP]
            f.write(json.dumps({k: row.get(k) for k in keep + ("internal_links_out",)}) + "\n")
            f.flush()
            print(f"{i}/{len(targets)} {row.get('status')} {url}", file=sys.stderr)
            time.sleep(delay)
    return {"out": out, "targets": len(targets), "already_done": len(done)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("page", help="one URL: redirect chain, head, headings, JSON-LD, links, images")
    p.add_argument("url")
    p.add_argument("--ua", default="browser", help="browser, googlebot, bingbot or a full user-agent string")
    p.add_argument("--text", action="store_true", help="include visible text")
    r = sub.add_parser("robots", help="robots.txt rules per search and AI crawler, plus llms.txt status")
    r.add_argument("origin")
    r.add_argument("--paths", nargs="*", default=["/"])
    r.add_argument("--agents", nargs="*")
    s = sub.add_parser("sitemap", help="all URLs from a sitemap or sitemap index")
    s.add_argument("url")
    s.add_argument("--limit", type=int, default=5000)
    c = sub.add_parser("crawl", help="throttled crawl to a JSONL file, resumable")
    c.add_argument("start", help="a sitemap .xml URL or a start page")
    c.add_argument("--out", required=True)
    c.add_argument("--limit", type=int, default=200)
    c.add_argument("--delay", type=float, default=1.0)
    c.add_argument("--ua", default="browser")
    a = ap.parse_args()
    if a.cmd == "page":
        out = page(a.url, a.ua, a.text)
    elif a.cmd == "robots":
        out = robots(a.origin, a.agents, tuple(a.paths))
    elif a.cmd == "sitemap":
        out = sitemap(a.url, a.limit)
    else:
        out = crawl(a.start, a.out, a.limit, a.delay, a.ua)
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False, default=str)
    print()


if __name__ == "__main__":
    main()
