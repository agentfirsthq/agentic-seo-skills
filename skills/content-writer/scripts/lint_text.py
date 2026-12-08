#!/usr/bin/env python3
"""Lint a markdown draft: banned phrases, unsourced claims, answer-first opening, question headings.

Exit status 1 when there are banned phrases or unsourced claims, so a draft is not reported as done.
"""

import argparse
import json
import pathlib
import re
import sys

DEFAULT_PHRASES = pathlib.Path(__file__).resolve().parent.parent / "references" / "banned-phrases.txt"
LINK = re.compile(r"\]\(https?://[^)]+\)")
CLAIMS = [
    ("percent", re.compile(r"\b\d+(?:[.,]\d+)?\s?%")),
    ("money", re.compile(r"[$€£]\s?\d[\d,.]*|\b\d[\d,.]*\s?(?:USD|EUR|GBP)\b")),
    ("year", re.compile(r"\b(?:19|20)\d{2}\b")),
    ("quantity", re.compile(r"\b\d[\d,.]*\s?(?:million|billion|thousand|k|x|times|users|customers|people|companies|hours|days|minutes)\b", re.I)),
    ("attribution", re.compile(r"\b(?:according to|a study|studies show|research shows|survey|reported by|experts say|data shows)\b", re.I)),
    ("quote", re.compile(r"[\"“][^\"”]{20,}[\"”]")),
    ("superlative", re.compile(r"\b(?:the (?:best|fastest|cheapest|only|leading|most popular)|number one|#1)\b", re.I)),
    ("first_person_experience", re.compile(r"\b(?:we tested|i tested|we tried|i tried|in our experience|we found that|i found that|our testing)\b", re.I)),
]
PLACEHOLDER = re.compile(r"\[(?:VERIFY|SOURCE NEEDED|TODO|ADD)[^\]]*\]", re.I)


def load_phrases(path):
    phrases = []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip().lower().replace("’", "'")
        if line and not line.startswith("#"):
            phrases.append(line)
    return phrases


def paragraphs(text):
    """Yield (first_line_number, paragraph_text) for blank-line separated blocks."""
    block, start = [], 1
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip():
            if not block:
                start = i
            block.append(line)
        elif block:
            yield start, "\n".join(block)
            block = []
    if block:
        yield start, "\n".join(block)


def lint(text, phrases):
    plain = text.replace("’", "'")
    banned = []
    for i, line in enumerate(plain.splitlines(), 1):
        low = line.lower()
        for p in phrases:
            if re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", low):
                banned.append({"line": i, "phrase": p, "context": line.strip()[:120]})
    claims, headings, first_para_words = [], [], None
    for start, para in paragraphs(plain):
        if para.lstrip().startswith("#"):
            for line in para.splitlines():
                m = re.match(r"^(#{1,6})\s+(.*)", line)
                if m:
                    headings.append({"level": len(m.group(1)), "text": m.group(2).strip()})
            continue
        if first_para_words is None:
            first_para_words = len(re.findall(r"\w+", re.sub(r"\]\([^)]*\)", "]", para)))
        if para.lstrip().startswith(("|", "```", "---")):
            continue
        sourced = bool(LINK.search(para))
        for kind, rx in CLAIMS:
            for m in rx.finditer(para):
                claims.append({"line": start, "kind": kind, "text": para[max(0, m.start() - 40):m.end() + 40].replace("\n", " "),
                               "sourced_in_paragraph": sourced})
    placeholders = [{"line": text[: m.start()].count("\n") + 1, "text": m.group(0)} for m in PLACEHOLDER.finditer(text)]
    h2 = [h for h in headings if h["level"] == 2]
    unsourced = [c for c in claims if not c["sourced_in_paragraph"] and c["kind"] != "year"]
    return {
        "words": len(re.findall(r"\w+", text)),
        "first_paragraph_words": first_para_words,
        "h2_count": len(h2),
        "h2_as_questions": sum(1 for h in h2 if h["text"].endswith("?")),
        "banned_phrases": banned,
        "claims_to_verify": claims,
        "unsourced_claims": len(unsourced),
        "open_placeholders": placeholders,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("draft")
    ap.add_argument("--phrases", default=str(DEFAULT_PHRASES))
    a = ap.parse_args()
    out = lint(pathlib.Path(a.draft).read_text(), load_phrases(a.phrases))
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(1 if out["banned_phrases"] or out["unsourced_claims"] or out["open_placeholders"] else 0)


if __name__ == "__main__":
    main()
