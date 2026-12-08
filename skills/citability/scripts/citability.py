#!/usr/bin/env python3
"""Measure the parts of a page that make it easy to quote in an AI answer, from the raw HTML.

Usage: python3 scripts/citability.py <url> [--judged '{"specific_evidence":2,...}']
Needs scripts/seo_fetch.py next to it. The weights and cut-offs are conventions of this skill, not rules from
any search engine or AI vendor. Judged items (0-2 each) come from the agent reading quoted passages.
"""

import argparse
import json
import os
import re
import statistics
import sys
import urllib.parse
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_fetch import follow  # noqa: E402

SKIP = {"script", "style", "noscript", "template", "nav", "footer", "header", "aside", "form", "svg"}
BLOCKS = {"h1", "h2", "h3", "h4", "p", "li"}
QUESTION_START = re.compile(r"^(what|why|how|when|where|who|which|can|does|do|is|are|should|will)\b", re.I)
DEPENDENT_START = re.compile(r"^(this|that|these|those|it|they|such|here|he|she|also|however|but|and)\b", re.I)
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?")
DATE_TEXT = re.compile(r"\b(?:19|20)\d{2}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}\b", re.I)
ATTRIBUTION = re.compile(r"\b(according to|source:|per the|reported by|study by|survey by|data from)\b", re.I)

JUDGED_ITEMS = {
    "specific_evidence": "claims name who measured what, with a figure",
    "unique_information": "the page says something the top results do not",
    "entity_clarity": "the page says plainly who or what the subject is",
    "freshness": "dates and figures are current for the topic",
    "tone_neutral": "passages read as facts, not as sales copy",
}


class Blocks(HTMLParser):
    def __init__(self, restrict):
        super().__init__(convert_charrefs=True)
        self.restrict, self.main, self.skip = restrict, 0, 0
        self.blocks, self.cur, self.buf = [], None, []
        self.tables = self.lists = self.times = 0
        self.ext_links, self.host = [], ""

    def active(self):
        return self.skip == 0 and (not self.restrict or self.main > 0)

    def flush(self):
        if self.cur:
            text = " ".join("".join(self.buf).split())
            if text:
                self.blocks.append((self.cur, text))
        self.cur, self.buf = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("main", "article"):
            self.main += 1
        if tag in SKIP:
            self.skip += 1
        if not self.active():
            return
        if tag in BLOCKS:
            self.flush()
            self.cur = tag
        elif tag == "table":
            self.tables += 1
        elif tag in ("ul", "ol"):
            self.lists += 1
        elif tag == "time":
            self.times += 1
        elif tag == "a" and self.cur in ("p", "li"):
            href = a.get("href") or ""
            if href.startswith("http") and urllib.parse.urlparse(href).netloc != self.host:
                self.ext_links.append(href)

    def handle_endtag(self, tag):
        if tag in BLOCKS and self.cur == tag:
            self.flush()
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag in ("main", "article") and self.main:
            self.main -= 1

    def handle_data(self, data):
        if self.cur and self.active():
            self.buf.append(data)


def ramp(value, zero, one):
    if one == zero:
        return 0.0
    return max(0.0, min(1.0, (value - zero) / (one - zero)))


def analyze(url):
    chain, _, body = follow(url)
    restrict = bool(re.search(r"<(main|article)[\s>]", body, re.I))
    p = Blocks(restrict)
    p.host = urllib.parse.urlparse(chain[-1]["url"]).netloc
    p.feed(body)
    p.flush()
    paras = [t for k, t in p.blocks if k == "p"]
    words = lambda s: len(s.split())  # noqa: E731
    counts = [words(t) for t in paras]
    body_text = " ".join(t for _, t in p.blocks)
    total_words = max(words(body_text), 1)
    h1_idx = next((i for i, (k, _) in enumerate(p.blocks) if k == "h1"), -1)
    first = next((t for k, t in p.blocks[h1_idx + 1:] if k == "p"), "")
    subheads = [t for k, t in p.blocks if k in ("h2", "h3")]
    questions = [h for h in subheads if h.endswith("?") or QUESTION_START.match(h)]
    dependent = [t for t in paras if DEPENDENT_START.match(t)]
    numbers = NUMBER.findall(body_text)
    has_date = bool(p.times or DATE_TEXT.search(body_text) or re.search(r'"date(Published|Modified)"', body))
    capitalized = re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*\b", body_text)

    m = {
        "words_in_body": total_words,
        "paragraphs": len(paras),
        "paragraph_words_median": statistics.median(counts) if counts else 0,
        "paragraphs_over_120_words": [t[:160] for t in paras if words(t) > 120][:5],
        "first_paragraph_words": words(first),
        "first_paragraph": first[:300],
        "share_paragraphs_20_to_120_words": round(sum(1 for c in counts if 20 <= c <= 120) / len(counts), 2) if counts else 0,
        "share_paragraphs_starting_dependent": round(len(dependent) / len(paras), 2) if paras else 0,
        "dependent_paragraph_examples": [t[:160] for t in dependent][:5],
        "subheadings": len(subheads), "question_subheadings": len(questions),
        "share_question_subheadings": round(len(questions) / len(subheads), 2) if subheads else 0,
        "numbers_per_100_words": round(len(numbers) * 100 / total_words, 1),
        "external_links_in_text": len(p.ext_links), "attribution_phrases": len(ATTRIBUTION.findall(body_text)),
        "lists": p.lists, "tables": p.tables,
        "has_date_signal": has_date,
        "capitalized_phrases_per_100_words_proxy": round(len(capitalized) * 100 / total_words, 1),
        "content_scope": "main/article element" if restrict else "body without nav, header, footer, aside",
    }
    fw = m["first_paragraph_words"]
    score = {
        "answer_first_paragraph": (10, 1.0 if 20 <= fw <= 80 else 0.5 if 80 < fw <= 120 else 0.0),
        "paragraph_size": (10, m["share_paragraphs_20_to_120_words"]),
        "paragraphs_stand_alone": (5, 1 - ramp(m["share_paragraphs_starting_dependent"], 0.1, 0.4)),
        "question_subheadings": (5, ramp(m["share_question_subheadings"], 0.0, 0.3)),
        "numbers": (5, ramp(m["numbers_per_100_words"], 0.0, 2.0)),
        "sources": (5, ramp(max(m["external_links_in_text"], m["attribution_phrases"]), 0, 3)),
        "lists_or_tables": (5, 0.5 * (p.lists > 0) + 0.5 * (p.tables > 0) if not (p.lists and p.tables) else 1.0),
        "date_signal": (5, 1.0 if has_date else 0.0),
    }
    measured = {k: round(w * v, 1) for k, (w, v) in score.items()}
    return {"url": chain[-1]["url"], "status": chain[-1]["status"], "metrics": m,
            "measured_points": measured, "measured_total_of_50": round(sum(measured.values()), 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url")
    ap.add_argument("--judged", help="JSON of judged items, each 0, 1 or 2: " + ", ".join(JUDGED_ITEMS))
    a = ap.parse_args()
    out = analyze(a.url)
    if a.judged:
        j = json.loads(a.judged)
        bad = [k for k in j if k not in JUDGED_ITEMS or j[k] not in (0, 1, 2)]
        if bad:
            sys.exit(f"invalid judged items: {bad}; allowed {list(JUDGED_ITEMS)} with values 0, 1, 2")
        out["judged"] = j
        out["judged_total_of_50"] = round(sum(j.values()) * 50 / (2 * len(JUDGED_ITEMS)), 1)
        out["total_of_100"] = round(out["measured_total_of_50"] + out["judged_total_of_50"], 1)
        out["judged_items_missing"] = [k for k in JUDGED_ITEMS if k not in j]
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
