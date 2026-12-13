"""Extract SEO-relevant facts from an HTML document using only the standard library."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin

SKIP_TEXT_TAGS = {"script", "style", "noscript", "template", "svg", "head", "title"}
BLOCK_TAGS = {
    "p", "div", "section", "article", "header", "footer", "nav", "main", "aside", "li", "ul", "ol",
    "table", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "br", "span", "a", "label",
    "button", "form", "dd", "dt", "dl", "blockquote", "figure", "figcaption",
}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CJK_RE = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")
WORD_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)

FORM_IFRAME_HOSTS = (
    "hsforms", "hubspot", "mktoweb", "marketo", "typeform", "jotform", "docs.google.com/forms",
    "forms.office", "formstack", "wufoo", "cognitoforms", "tally.so", "paperform", "zohopublic",
)


DECORATIVE_RE = re.compile(r"icon|logo|sprite|spacer|pixel|blank|arrow|bullet|bg[-_]|background|divider|placeholder", re.I)


LAZY_SRC_ATTRS = ("data-lazy-src", "data-src", "data-original", "data-hmm-src", "data-orig-src")


def _image_src(attrs: Dict[str, str]) -> str:
    """Real image URL, looking past lazy-load placeholders (data: URIs, 1px gifs)."""
    src = attrs.get("src", "").strip()
    if src and not src.startswith("data:"):
        return src
    for key in LAZY_SRC_ATTRS:
        if attrs.get(key, "").strip():
            return attrs[key].strip()
    for key in ("data-lazy-srcset", "data-srcset", "srcset"):
        if attrs.get(key, "").strip():
            return attrs[key].strip().split(",")[0].split()[0]
    return src


def _looks_like_content_image(src: str, attrs: Dict[str, str]) -> bool:
    """Empty alt is correct for decorative images; flag only images that look like real content."""
    if attrs.get("role") == "presentation" or attrs.get("aria-hidden") == "true":
        return False
    if DECORATIVE_RE.search(src.rsplit("/", 1)[-1]):
        return False
    for dim in ("width", "height"):
        value = attrs.get(dim, "").strip().rstrip("px")
        if value.isdigit() and int(value) < 100:
            return False
    return True


def count_words(text: str) -> int:
    cjk = len(CJK_RE.findall(text))
    latin = len(WORD_RE.findall(CJK_RE.sub(" ", text)))
    return latin + (cjk + 1) // 2


@dataclass
class Link:
    href: str
    text: str
    rel: str = ""


@dataclass
class PageFacts:
    url: str
    lang: str = ""
    title: Optional[str] = None
    meta: Dict[str, str] = field(default_factory=dict)
    canonical: Optional[str] = None
    hreflangs: List[Tuple[str, str]] = field(default_factory=list)
    headings: Dict[str, List[str]] = field(default_factory=lambda: {"h1": [], "h2": [], "h3": []})
    images: int = 0
    images_missing_alt: List[str] = field(default_factory=list)
    images_empty_alt: List[str] = field(default_factory=list)
    links: List[Link] = field(default_factory=list)
    forms: int = 0
    lead_forms: int = 0
    form_iframes: int = 0
    scripts: int = 0
    tables: int = 0
    definition_lists: int = 0
    jsonld_raw: List[str] = field(default_factory=list)
    jsonld: List[Any] = field(default_factory=list)
    jsonld_errors: int = 0
    schema_types: List[str] = field(default_factory=list)
    microdata_types: List[str] = field(default_factory=list)
    text: str = ""
    words: int = 0

    @property
    def h1(self) -> List[str]:
        return self.headings["h1"]

    def meta_robots(self) -> str:
        return " ".join(v for k, v in self.meta.items() if k in ("robots", "googlebot")).lower()


class _Parser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.facts = PageFacts(url=base_url)
        self._skip_depth = 0
        self._in_title = False
        self._title_parts: List[str] = []
        self._heading: Optional[str] = None
        self._heading_parts: List[str] = []
        self._link: Optional[Dict[str, Any]] = None
        self._jsonld: Optional[List[str]] = None
        self._form_stack: List[Dict[str, bool]] = []
        self._text: List[str] = []
        self._noscript = 0

    # --- helpers -------------------------------------------------------
    def _abs(self, href: str) -> str:
        return urljoin(self.base_url, href.strip())

    def handle_starttag(self, tag: str, attrs_list) -> None:  # noqa: C901 - flat dispatcher
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        f = self.facts
        if tag == "base" and attrs.get("href"):
            self.base_url = self._abs(attrs["href"])
        if tag == "html":
            f.lang = attrs.get("lang", "").strip()
        elif tag == "title" and f.title is None:
            self._in_title = True
        elif tag == "meta":
            key = (attrs.get("name") or attrs.get("property") or attrs.get("http-equiv") or "").lower().strip()
            if key and key not in f.meta:
                f.meta[key] = attrs.get("content", "").strip()
        elif tag == "link":
            rel = attrs.get("rel", "").lower().split()
            href = attrs.get("href", "")
            if "canonical" in rel and href and f.canonical is None:
                f.canonical = self._abs(href)
            if "alternate" in rel and attrs.get("hreflang") and href:
                f.hreflangs.append((attrs["hreflang"].strip(), self._abs(href)))
        elif tag in ("h1", "h2", "h3"):
            self._heading = tag
            self._heading_parts = []
        elif tag == "img" and not self._noscript:
            f.images += 1
            src = _image_src(attrs)
            src = self._abs(src) if src else ""
            if "alt" not in attrs:
                f.images_missing_alt.append(src)
            elif not attrs["alt"].strip() and _looks_like_content_image(src, attrs):
                f.images_empty_alt.append(src)
        elif tag == "a":
            self._link = {"href": attrs.get("href", ""), "rel": attrs.get("rel", ""), "text": [],
                          "label": attrs.get("aria-label", "") or attrs.get("title", "")}
        elif tag == "form":
            f.forms += 1
            self._form_stack.append({"email": False, "textarea": False, "tel": False})
        elif tag in ("input", "textarea") and self._form_stack:
            itype = attrs.get("type", "text").lower()
            name = (attrs.get("name", "") + " " + attrs.get("id", "")).lower()
            cur = self._form_stack[-1]
            if tag == "textarea":
                cur["textarea"] = True
            if itype == "email" or "email" in name or "mail" in name:
                cur["email"] = True
            if itype == "tel" or "phone" in name or "tel" in name:
                cur["tel"] = True
        elif tag == "iframe":
            src = attrs.get("src", "") + attrs.get("data-src", "")
            if any(h in src for h in FORM_IFRAME_HOSTS):
                f.form_iframes += 1
        elif tag == "script":
            f.scripts += 1
            if "ld+json" in attrs.get("type", "").lower():
                self._jsonld = []
        elif tag == "table":
            f.tables += 1
        elif tag == "dl":
            f.definition_lists += 1
        if "itemtype" in attrs:
            f.microdata_types.append(attrs["itemtype"].rstrip("/").split("/")[-1])
        if tag == "noscript":
            self._noscript += 1
        if tag in SKIP_TEXT_TAGS and tag not in VOID_TAGS:
            self._skip_depth += 1
        if tag in BLOCK_TAGS:
            self._sep()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP_TEXT_TAGS and tag not in VOID_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)

    def handle_endtag(self, tag: str) -> None:
        f = self.facts
        if tag == "title" and self._in_title:
            self._in_title = False
            f.title = re.sub(r"\s+", " ", "".join(self._title_parts)).strip()
        elif tag == self._heading:
            text = re.sub(r"\s+", " ", "".join(self._heading_parts)).strip()
            f.headings[tag].append(text)
            self._heading = None
        elif tag == "a" and self._link is not None:
            text = re.sub(r"\s+", " ", "".join(self._link["text"])).strip() or self._link["label"]
            href = self._link["href"]
            if href and not href.startswith(("javascript:", "#")):
                f.links.append(Link(href=self._abs(href), text=text, rel=self._link["rel"]))
            self._link = None
        elif tag == "form" and self._form_stack:
            cur = self._form_stack.pop()
            if cur["textarea"] or (cur["email"] and cur["tel"]):
                f.lead_forms += 1
        elif tag == "noscript":
            self._noscript = max(0, self._noscript - 1)
        elif tag == "script" and self._jsonld is not None:
            f.jsonld_raw.append("".join(self._jsonld))
            self._jsonld = None
        if tag in SKIP_TEXT_TAGS and tag not in VOID_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        if tag in BLOCK_TAGS:
            self._sep()

    def _sep(self) -> None:
        if self._heading:
            self._heading_parts.append(" ")
        if self._link is not None:
            self._link["text"].append(" ")
        self._text.append(" ")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
            return
        if self._jsonld is not None:
            self._jsonld.append(data)
            return
        if self._heading:
            self._heading_parts.append(data)
        if self._link is not None:
            self._link["text"].append(data)
        if self._skip_depth == 0:
            self._text.append(data)

    def close(self) -> None:
        super().close()
        f = self.facts
        if f.title is None and self._title_parts:
            f.title = re.sub(r"\s+", " ", "".join(self._title_parts)).strip()
        f.text = re.sub(r"\s+", " ", "".join(self._text)).strip()
        f.words = count_words(f.text)


def _collect_types(node: Any, out: List[str]) -> None:
    if isinstance(node, dict):
        t = node.get("@type")
        if isinstance(t, str):
            out.append(t)
        elif isinstance(t, list):
            out.extend(x for x in t if isinstance(x, str))
        for v in node.values():
            _collect_types(v, out)
    elif isinstance(node, list):
        for item in node:
            _collect_types(item, out)


def iter_schema_nodes(data: Any):
    """Yield every dict node in parsed JSON-LD (handles @graph and nesting)."""
    if isinstance(data, dict):
        yield data
        for v in data.values():
            yield from iter_schema_nodes(v)
    elif isinstance(data, list):
        for item in data:
            yield from iter_schema_nodes(item)


def parse_html(html: str, url: str) -> PageFacts:
    p = _Parser(url)
    try:
        p.feed(html)
        p.close()
    except Exception:  # HTMLParser is lenient, but never let one bad page kill an audit
        p.facts.text = p.facts.text or ""
    f = p.facts
    for raw in f.jsonld_raw:
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except ValueError:
            # tolerate a common mistake: trailing commas / HTML comments around JSON
            cleaned = re.sub(r",\s*([}\]])", r"\1", raw.replace("<!--", "").replace("-->", ""))
            try:
                data = json.loads(cleaned)
            except ValueError:
                f.jsonld_errors += 1
                continue
        f.jsonld.append(data)
        _collect_types(data, f.schema_types)
    f.schema_types = sorted(set(f.schema_types) | set(f.microdata_types))
    return f
