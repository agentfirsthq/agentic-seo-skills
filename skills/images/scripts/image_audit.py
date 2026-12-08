#!/usr/bin/env python3
"""List every <img> on a page from the raw HTML and add the image's real content-type and size from a HEAD request.

Usage: python3 scripts/image_audit.py <page-url> [--above-fold 2] [--limit 40]
Needs scripts/seo_fetch.py next to it. Thresholds are conventions, not Google rules.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_fetch import USER_AGENTS, follow  # noqa: E402

KB_WARN = 200
KB_HIGH = 500
GENERIC_NAME = re.compile(r"^(img|image|dsc|dscn|screenshot|photo|pic|untitled|download|unnamed)[-_ ]?\d*$|^\d+$|^[0-9a-f]{16,}$", re.I)


class Imgs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images, self.sources, self.skip = [], 0, 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag in ("noscript", "template"):
            self.skip += 1
        elif tag == "source" and a.get("srcset"):
            self.sources += 1
        elif tag == "img" and not self.skip:
            self.images.append({**a, "order": len(self.images) + 1, "has_alt_attr": "alt" in a})

    def handle_endtag(self, tag):
        if tag in ("noscript", "template") and self.skip:
            self.skip -= 1


def head(url):
    for method, extra in (("HEAD", {}), ("GET", {"Range": "bytes=0-0"})):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENTS["browser"], **extra})
        try:
            r = urllib.request.urlopen(req, timeout=15)
        except urllib.error.HTTPError as e:
            last = {"status": e.code, "content_type": None, "bytes": None, "error": f"HTTP {e.code}"}
            if e.code in (403, 405, 501) and method == "HEAD":
                continue
            return last
        except Exception as e:  # noqa: BLE001
            last = {"status": None, "content_type": None, "bytes": None, "error": f"{type(e).__name__}: {e}"}
            continue
        h = r.headers
        size = h.get("Content-Length")
        if h.get("Content-Range"):
            size = h["Content-Range"].rsplit("/", 1)[-1]
        return {"status": r.status, "content_type": h.get("Content-Type"), "bytes": int(size) if size and size.isdigit() else None, "error": None}
    return last


def audit(page_url, above_fold, limit):
    chain, _, body = follow(page_url)
    parser = Imgs()
    parser.feed(body)
    rows = []
    for img in parser.images[:limit]:
        src = img.get("src", "")
        data_src = img.get("data-src") or img.get("data-lazy-src") or ""
        url = urllib.parse.urljoin(chain[-1]["url"], src or data_src) if (src or data_src) and not src.startswith("data:") else ""
        flags = []
        if not url:
            flags.append("no_src" if not src else "inline_data_uri")
        elif not src and data_src:
            flags.append("src_only_in_data_attribute")
        if not img["has_alt_attr"]:
            flags.append("alt_attribute_missing")
        elif img.get("alt", "").strip() == "":
            flags.append("alt_empty")
        if not (img.get("width") and img.get("height")):
            flags.append("width_height_missing")
        lazy = img.get("loading", "").lower() == "lazy"
        if lazy and img["order"] <= above_fold:
            flags.append("lazy_loaded_above_the_fold")
        if not lazy and img["order"] > 4 and not img.get("fetchpriority"):
            flags.append("below_fold_candidate_not_lazy")
        info = {"status": None, "content_type": None, "bytes": None, "error": None}
        if url:
            name = os.path.splitext(os.path.basename(urllib.parse.urlparse(url).path))[0]
            if GENERIC_NAME.match(name):
                flags.append("generic_filename")
            info = head(url)
            kb = info["bytes"] / 1024 if info["bytes"] else None
            if info["status"] not in (200, 206):
                flags.append(f"fetch_failed_{info['status']}")
            if kb and kb > KB_HIGH:
                flags.append(f"over_{KB_HIGH}KB")
            elif kb and kb > KB_WARN:
                flags.append(f"over_{KB_WARN}KB")
            ct = (info["content_type"] or "").lower()
            if ct in ("image/jpeg", "image/png") and kb and kb > 100:
                flags.append("modern_format_candidate")
        rows.append({"order": img["order"], "url": url, "alt": img.get("alt"), "width": img.get("width"), "height": img.get("height"),
                     "loading": img.get("loading"), "fetchpriority": img.get("fetchpriority"), "srcset": bool(img.get("srcset")),
                     **info, "flags": flags})
    return {"page": chain[-1]["url"], "page_status": chain[-1]["status"], "img_tags": len(parser.images),
            "picture_sources": parser.sources, "checked": len(rows), "images": rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url")
    ap.add_argument("--above-fold", type=int, default=2, help="treat the first N images in document order as above the fold")
    ap.add_argument("--limit", type=int, default=40)
    a = ap.parse_args()
    json.dump(audit(a.url, a.above_fold, a.limit), sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
