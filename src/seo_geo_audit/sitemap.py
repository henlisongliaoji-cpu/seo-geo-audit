"""XML sitemap discovery and parsing (sitemap index + urlset, gzip aware)."""

from __future__ import annotations

import gzip
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import List, Tuple

from .fetch import Fetcher


@dataclass
class SitemapResult:
    files: List[str] = field(default_factory=list)       # sitemap files read successfully
    failed: List[Tuple[str, str]] = field(default_factory=list)  # (url, reason)
    urls: List[str] = field(default_factory=list)
    truncated: bool = False


def parse_sitemap(body: bytes) -> Tuple[str, List[str]]:
    """Return (kind, locs) where kind is 'index', 'urlset' or 'invalid'."""
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            return "invalid", []
    if b"<!DOCTYPE" in body[:200].upper():
        return "invalid", []  # refuse DTDs: no entity expansion tricks
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return "invalid", []
    tag = root.tag.rsplit("}", 1)[-1].lower()
    locs = [el.text.strip() for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "loc" and el.text]
    if tag == "sitemapindex":
        return "index", locs
    if tag == "urlset":
        # only <url><loc>, not image/video locs
        locs = []
        for url_el in root:
            if url_el.tag.rsplit("}", 1)[-1] != "url":
                continue
            for child in url_el:
                if child.tag.rsplit("}", 1)[-1] == "loc" and child.text:
                    locs.append(child.text.strip())
                    break
        return "urlset", locs
    if tag == "rss":  # Google also accepts RSS 2.0 feeds as sitemaps
        return "urlset", [el.text.strip() for el in root.iter("link") if el.text and el.text.strip()][1:] or []
    if tag == "feed":  # ...and Atom feeds
        links = []
        for entry in root:
            if entry.tag.rsplit("}", 1)[-1] != "entry":
                continue
            for child in entry:
                if child.tag.rsplit("}", 1)[-1] == "link" and child.get("href"):
                    links.append(child.get("href").strip())
                    break
        return "urlset", links
    return "invalid", []


def collect(fetcher: Fetcher, sitemap_urls: List[str], max_urls: int = 10000, max_files: int = 25) -> SitemapResult:
    result = SitemapResult()
    queue = list(dict.fromkeys(sitemap_urls))
    seen = set()
    while queue and len(seen) < max_files:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        resp = fetcher.get(url)
        if not resp.ok:
            result.failed.append((url, resp.error or f"HTTP {resp.status}"))
            continue
        kind, locs = parse_sitemap(resp.body)
        if kind == "invalid":
            result.failed.append((url, "not a valid XML sitemap"))
            continue
        result.files.append(url)
        if kind == "index":
            queue.extend(l for l in locs if l not in seen)
        else:
            for loc in locs:
                if len(result.urls) >= max_urls:
                    result.truncated = True
                    break
                result.urls.append(loc)
    if queue:
        result.truncated = True
    result.urls = list(dict.fromkeys(result.urls))
    return result
