"""Run the audit: discover pages, fetch them, apply checks, score the result."""

from __future__ import annotations

import datetime as _dt
import ipaddress
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlsplit, urlunsplit

from . import sitemap as sitemap_mod
from .fetch import Fetcher, Response
from .parse import PageFacts, iter_schema_nodes, parse_html
from .robots import Robots, bot_access, parse_robots

SEVERITY_WEIGHT = {"critical": 35, "high": 18, "medium": 9, "low": 4, "info": 0}
SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"]
CATEGORY_WEIGHT = {"crawl": 25, "onpage": 20, "geo": 20, "schema": 15, "intl": 10, "b2b": 10}

CONTACT_WORDS = (
    r"contact|contacto|contato|kontakt|contatti|contactez|contactenos|inquiry|enquiry|quote|quotation|"
    r"presupuesto|cotiza|cotizacion|devis|rfq|angebot|preventivo|联系|询价|お問い合わせ|문의|связ|контакт"
)
CONTACT_RE = re.compile(CONTACT_WORDS, re.I)  # for link text
# for URL paths: the keyword must start a path segment, e.g. /contact-us/ but not /copper-contact-strip/
CONTACT_PATH_RE = re.compile(r"(^|/)(get-a-|request-a-|free-)?(" + CONTACT_WORDS + r")([-_./]|$)", re.I)
PRODUCT_URL_RE = re.compile(
    r"/(products?|productos?|produits?|produkte?|prodotti|machines?|machinery|equipment|maquinas?|"
    r"items?|catalog|catalogue|shop|p)/[^/]+", re.I,
)
LANG_CODES = {
    "en", "es", "fr", "de", "it", "pt", "ru", "ar", "zh", "ja", "ko", "nl", "pl", "tr", "vi", "th", "id",
    "ms", "cs", "sv", "da", "fi", "no", "nb", "he", "hi", "uk", "ro", "hu", "el", "bg", "fa", "ca", "eu",
    "gl", "sk", "sl", "hr", "sr", "lt", "lv", "et", "bn", "ur", "tl", "sw",
}
HREFLANG_RE = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{4})?(-([a-z]{2}|\d{3}))?)$", re.I)
SEARCH_BOTS = {"Googlebot", "Bingbot"}
THIN_WORDS = 250


@dataclass
class Issue:
    id: str
    category: str
    severity: str
    params: Dict[str, object] = field(default_factory=dict)
    urls: List[str] = field(default_factory=list)
    affected: int = 0
    scope: str = "site"  # "site" or "page"


@dataclass
class Passed:
    id: str
    category: str
    params: Dict[str, object] = field(default_factory=dict)


@dataclass
class PageResult:
    url: str
    final_url: str
    status: int
    error: Optional[str]
    redirects: int
    source: str
    elapsed: float
    facts: Optional[PageFacts] = None
    noindex: bool = False

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status < 300


@dataclass
class AuditResult:
    url: str
    final_url: str
    date: str
    pages: List[PageResult] = field(default_factory=list)
    issues: List[Issue] = field(default_factory=list)
    passed: List[Passed] = field(default_factory=list)
    bots: List[Dict[str, object]] = field(default_factory=list)
    scores: Dict[str, int] = field(default_factory=dict)
    score: int = 0
    grade: str = "F"
    sitemap_urls: int = 0
    requests: int = 0

    def to_dict(self) -> Dict[str, object]:
        from dataclasses import asdict

        d = asdict(self)
        for p in d["pages"]:
            facts = p.pop("facts") or {}
            p.update({
                "title": facts.get("title"),
                "description": (facts.get("meta") or {}).get("description"),
                "h1": (facts.get("headings") or {}).get("h1", []),
                "words": facts.get("words", 0),
                "canonical": facts.get("canonical"),
                "hreflang": len(facts.get("hreflangs") or []),
                "schema_types": facts.get("schema_types", []),
                "images_missing_alt": len(facts.get("images_missing_alt") or []),
                "images_empty_alt": len(facts.get("images_empty_alt") or []),
            })
        return d


# --------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------

def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, ""))


def bare_host(netloc: str) -> str:
    host = netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def _is_ip_or_local(host: str) -> bool:
    host = host.split(":")[0]
    if host in ("localhost",) or host.endswith(".localhost") or host.endswith(".test"):
        return True
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def _first_segment_lang(url: str) -> Optional[str]:
    seg = urlsplit(url).path.strip("/").split("/")[0].lower()
    code = seg.split("-")[0].split("_")[0]
    if code in LANG_CODES and re.fullmatch(r"[a-z]{2}([-_][a-z]{2,4})?", seg):
        return code
    return None


def _is_language_root(url: str) -> bool:
    path = urlsplit(url).path.strip("/")
    return not path or (_first_segment_lang(url) is not None and "/" not in path)


def _sample(urls: List[str], n: int) -> List[str]:
    if n <= 0 or not urls:
        return []
    if len(urls) <= n:
        return list(urls)
    step = (len(urls) - 1) / max(1, n - 1)
    picked = []
    for i in range(n):
        u = urls[round(i * step)]
        if u not in picked:
            picked.append(u)
    return picked


def is_product_page(page: PageResult) -> bool:
    f = page.facts
    if f and any(t in ("Product", "ProductGroup", "IndividualProduct") for t in f.schema_types):
        return True
    return bool(PRODUCT_URL_RE.search(urlsplit(page.final_url).path))


class _Collector:
    def __init__(self) -> None:
        self.issues: List[Issue] = []
        self.passed: List[Passed] = []

    def site(self, id_: str, category: str, severity: str, urls: Optional[List[str]] = None, **params) -> None:
        self.issues.append(Issue(id=id_, category=category, severity=severity, params=params,
                                 urls=list(urls or [])[:5], affected=len(urls or []), scope="site"))

    def pages(self, id_: str, category: str, severity: str, urls: List[str], total: int, **params) -> None:
        if not urls:
            return
        params.setdefault("total", total)
        self.issues.append(Issue(id=id_, category=category, severity=severity, params=params,
                                 urls=urls[:5], affected=len(urls), scope="page"))

    def ok(self, id_: str, category: str, **params) -> None:
        self.passed.append(Passed(id=id_, category=category, params=params))


# --------------------------------------------------------------------------------------------------
# main entry
# --------------------------------------------------------------------------------------------------

def run_audit(
    url: str,
    max_pages: int = 25,
    fetcher: Optional[Fetcher] = None,
    progress: Optional[Callable[[str], None]] = None,
) -> AuditResult:
    from . import PROJECT_URL, __version__

    say = progress or (lambda _msg: None)
    if "://" not in url:
        url = "https://" + url
    fetcher = fetcher or Fetcher(user_agent=f"Mozilla/5.0 (compatible; seo-geo-audit/{__version__}; +{PROJECT_URL})")
    col = _Collector()
    result = AuditResult(url=url, final_url=url, date=_dt.date.today().isoformat())

    # ---- homepage -------------------------------------------------------------------------------
    say(f"Fetching {url}")
    home = fetcher.get(url)
    if home.error:
        col.site("fetch_failed", "crawl", "critical", error=home.error)
        return _finish(result, col, fetcher)
    result.final_url = home.final_url
    if not home.ok:
        col.site("homepage_status", "crawl", "critical", status=home.status)
        return _finish(result, col, fetcher)

    base = urlsplit(home.final_url)
    origin = f"{base.scheme}://{base.netloc}"
    _check_transport(fetcher, url, home, col)

    # ---- robots.txt -----------------------------------------------------------------------------
    say("Reading robots.txt")
    robots_resp = fetcher.get(origin + "/robots.txt")
    robots: Optional[Robots] = None
    if robots_resp.ok and "html" not in robots_resp.content_type:
        robots = parse_robots(robots_resp.text)
        col.ok("robots_ok", "crawl")
    else:
        col.site("robots_missing", "crawl", "medium")
    result.bots = bot_access(robots, "/")
    _check_bots(result.bots, robots, col)

    # ---- llms.txt -------------------------------------------------------------------------------
    llms = fetcher.get(origin + "/llms.txt")
    if llms.ok and "html" not in llms.content_type and llms.body.strip():
        col.ok("llms_txt_ok", "geo")
    else:
        col.site("llms_txt_missing", "geo", "low")

    # ---- sitemap --------------------------------------------------------------------------------
    say("Reading sitemap")
    declared = list(robots.sitemaps) if robots else []
    candidates = declared or [origin + p for p in ("/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml", "/wp-sitemap.xml")]
    sm = sitemap_mod.SitemapResult()
    for cand in ([declared] if declared else [[c] for c in candidates]):
        sm = sitemap_mod.collect(fetcher, cand)
        if sm.files:
            break
    result.sitemap_urls = len(sm.urls)
    if sm.files:
        col.ok("sitemap_ok", "crawl", count=len(sm.urls))
        if not declared and robots is not None:
            col.site("sitemap_not_in_robots", "crawl", "low")
    else:
        col.site("sitemap_missing", "crawl", "high")
    if declared and sm.failed:
        col.site("sitemap_failed", "crawl", "medium", urls=[u for u, _ in sm.failed], count=len(sm.failed))

    # ---- choose pages ---------------------------------------------------------------------------
    home_facts = parse_html(home.text, home.final_url)
    same_site = [u for u in sm.urls if bare_host(urlsplit(u).netloc) == bare_host(base.netloc)]
    pages_to_fetch = _choose_pages(home.final_url, home_facts, same_site, max_pages)

    # ---- fetch pages ----------------------------------------------------------------------------
    sitemap_set = {normalize_url(u) for u in same_site}
    for i, (page_url, source) in enumerate(pages_to_fetch, 1):
        say(f"[{i}/{len(pages_to_fetch)}] {page_url}")
        resp = home if page_url == home.final_url else fetcher.get(page_url)
        pr = PageResult(url=page_url, final_url=resp.final_url, status=resp.status, error=resp.error,
                        redirects=len(resp.redirects), source=source, elapsed=round(resp.elapsed, 2))
        if resp.ok and "html" in (resp.content_type or "text/html"):
            pr.facts = home_facts if resp is home else parse_html(resp.text, resp.final_url)
            pr.noindex = "noindex" in pr.facts.meta_robots() or "noindex" in resp.header("x-robots-tag").lower()
        result.pages.append(pr)

    # ---- page-level checks ----------------------------------------------------------------------
    _check_pages(result, col, sitemap_set)
    _check_international(result, col, same_site)
    _check_schema(result, col)
    _check_geo(result, col)
    _check_b2b(result, col, home_facts)
    return _finish(result, col, fetcher)


def _choose_pages(home_url: str, home_facts: PageFacts, sitemap_urls: List[str], max_pages: int) -> List[Tuple[str, str]]:
    chosen: List[Tuple[str, str]] = [(home_url, "home")]
    seen = {normalize_url(home_url)}

    def add(u: str, src: str) -> None:
        n = normalize_url(u)
        if n not in seen and len(chosen) < max_pages:
            seen.add(n)
            chosen.append((u, src))

    pool = list(sitemap_urls)
    source = "sitemap"
    if not pool:
        host = bare_host(urlsplit(home_url).netloc)
        pool = []
        for link in home_facts.links:
            parts = urlsplit(link.href)
            if parts.scheme in ("http", "https") and bare_host(parts.netloc) == host:
                clean = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))
                if not re.search(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|docx?|xlsx?|mp4)$", parts.path, re.I):
                    pool.append(clean)
        pool = list(dict.fromkeys(pool))
        source = "link"
    # make sure a contact page and a product page are in the sample when they exist
    for u in pool:
        if CONTACT_PATH_RE.search(urlsplit(u).path):
            add(u, source)
            break
    for u in pool:
        if PRODUCT_URL_RE.search(urlsplit(u).path):
            add(u, source)
            break
    for u in _sample(pool, max_pages):
        add(u, source)
    return chosen


def _check_transport(fetcher: Fetcher, url: str, home: Response, col: _Collector) -> None:
    final = urlsplit(home.final_url)
    if len(home.redirects) >= 3:
        col.site("redirect_chain", "crawl", "low", urls=[u for _, u in home.redirects], count=len(home.redirects))
    if home.final_elapsed > 3:
        col.site("slow_homepage", "crawl", "medium" if home.final_elapsed > 6 else "low",
                 seconds=round(home.final_elapsed, 1))
    local = _is_ip_or_local(final.netloc)
    if final.scheme != "https":
        if not local:
            col.site("no_https", "crawl", "high")
    else:
        col.ok("https_ok", "crawl")
        http_resp = fetcher.get(f"http://{final.netloc}/")
        if http_resp.error is None:
            if urlsplit(http_resp.final_url).scheme == "https":
                col.ok("http_redirect_ok", "crawl")
            else:
                col.site("http_not_redirected", "crawl", "high")
    if local:
        return
    host = final.netloc
    other = host[4:] if host.startswith("www.") else "www." + host
    alt = fetcher.get(f"{final.scheme}://{other}/")
    if alt.ok:
        if bare_host(urlsplit(alt.final_url).netloc) == bare_host(host) and urlsplit(alt.final_url).netloc != host:
            col.site("host_duplicate", "crawl", "medium", a=host, b=other)
        else:
            col.ok("host_ok", "crawl")


def _check_bots(bots: List[Dict[str, object]], robots: Optional[Robots], col: _Collector) -> None:
    def blocked(purpose: str) -> List[str]:
        return [str(b["bot"]) for b in bots if b["purpose"] == purpose and not b["allowed"]]

    if robots is not None and not robots.is_allowed("any-unnamed-crawler", "/")[0]:
        col.site("robots_blocks_all", "crawl", "critical")
    search = blocked("search")
    if search:
        col.site("search_bot_blocked", "crawl", "critical", bots=", ".join(search))
    ai_search = blocked("ai-search")
    if ai_search:
        col.site("ai_search_blocked", "geo", "high", bots=", ".join(ai_search))
    else:
        col.ok("ai_search_ok", "geo")
    training = blocked("training")
    if training:
        col.site("ai_training_blocked", "geo", "info", bots=", ".join(training))
    tools = blocked("seo-tool")
    if tools:
        col.site("seo_tools_blocked", "geo", "info", bots=", ".join(tools))


def _check_pages(result: AuditResult, col: _Collector, sitemap_set: set) -> None:
    pages = result.pages
    html_pages = [p for p in pages if p.facts]
    total = len(html_pages)
    errors = [p.url for p in pages if not p.ok]
    col.pages("page_errors", "crawl", "high", errors, len(pages))
    bad_sm = [p.url for p in pages if p.source == "sitemap" and (p.redirects or not p.ok)
              and normalize_url(p.url) in sitemap_set]
    col.pages("sitemap_bad_urls", "crawl", "medium", bad_sm, len([p for p in pages if p.source == "sitemap"]))
    col.pages("noindex", "crawl", "high", [p.final_url for p in html_pages if p.noindex], total)

    indexable = [p for p in html_pages if not p.noindex]
    col.pages("canonical_missing", "crawl", "low", [p.final_url for p in indexable if not p.facts.canonical], total)
    col.pages("canonical_elsewhere", "crawl", "low",
              [p.final_url for p in indexable if p.facts.canonical
               and normalize_url(p.facts.canonical) != normalize_url(p.final_url)], total)

    col.pages("title_missing", "onpage", "high", [p.final_url for p in indexable if not p.facts.title], total)
    col.pages("title_length", "onpage", "low",
              [p.final_url for p in indexable if p.facts.title and not (15 <= len(p.facts.title) <= 65)], total)
    col.pages("title_duplicate", "onpage", "medium", _dupes(indexable, lambda f: f.title), total)
    col.pages("desc_missing", "onpage", "medium",
              [p.final_url for p in indexable if not p.facts.meta.get("description")], total)
    col.pages("desc_length", "onpage", "low",
              [p.final_url for p in indexable if p.facts.meta.get("description")
               and not (50 <= len(p.facts.meta["description"]) <= 160)], total)
    col.pages("desc_duplicate", "onpage", "low", _dupes(indexable, lambda f: f.meta.get("description")), total)
    col.pages("h1_missing", "onpage", "medium", [p.final_url for p in indexable if not p.facts.h1], total)
    col.pages("h1_multiple", "onpage", "low", [p.final_url for p in indexable if len(p.facts.h1) > 1], total)
    missing_alt = [p for p in indexable if p.facts.images_missing_alt]
    col.pages("img_alt_missing", "onpage", "medium", [p.final_url for p in missing_alt], total,
              count=len({src for p in missing_alt for src in p.facts.images_missing_alt}))
    empty_alt = [p for p in indexable if p.facts.images_empty_alt]
    col.pages("img_alt_empty", "onpage", "low", [p.final_url for p in empty_alt], total,
              count=len({src for p in empty_alt for src in p.facts.images_empty_alt}))
    col.pages("thin_content", "onpage", "low",
              [p.final_url for p in indexable if p.facts.words < THIN_WORDS
               and not CONTACT_PATH_RE.search(urlsplit(p.final_url).path)], total, min_words=THIN_WORDS)
    col.pages("lang_missing", "onpage", "low", [p.final_url for p in html_pages if not p.facts.lang], total)
    col.pages("viewport_missing", "onpage", "medium",
              [p.final_url for p in html_pages if "viewport" not in p.facts.meta], total)

    home = html_pages[0] if html_pages and html_pages[0].source == "home" else None
    if home and home.facts.title and home.facts.h1:
        title_words = _keywords(home.facts.title)
        h1 = home.facts.h1[0]
        if title_words and not (title_words & _keywords(h1)):
            col.site("h1_title_mismatch", "onpage", "low", urls=[home.final_url], h1=h1[:80])


def _keywords(text: str) -> set:
    words = re.findall(r"[^\W_]{4,}", text.lower())
    cjk = re.findall(r"[一-鿿]{2}", text)
    return set(words) | set(cjk)


def _dupes(pages: List[PageResult], key) -> List[str]:
    groups: Dict[str, List[str]] = defaultdict(list)
    for p in pages:
        value = key(p.facts)
        if value:
            groups[value.strip().lower()].append(p.final_url)
    return [u for urls in groups.values() if len(urls) > 1 for u in urls]


def _check_international(result: AuditResult, col: _Collector, sitemap_urls: List[str]) -> None:
    pages = [p for p in result.pages if p.facts and not p.noindex]
    total = len(pages)
    all_codes = {code.lower() for p in pages for code, _ in p.facts.hreflangs}
    if not all_codes:
        langs = sorted({c for c in (_first_segment_lang(u) for u in sitemap_urls + [p.final_url for p in pages]) if c})
        if langs:
            col.site("hreflang_missing_multilang", "intl", "medium", langs=", ".join(langs))
        else:
            col.site("single_language", "intl", "info")
        return
    col.ok("hreflang_ok", "intl", count=len(all_codes - {"x-default"}))
    invalid = sorted({c for c in all_codes if not HREFLANG_RE.match(c)})
    if invalid:
        col.pages("hreflang_invalid", "intl", "medium",
                  [p.final_url for p in pages if any(c.lower() in invalid for c, _ in p.facts.hreflangs)],
                  total, codes=", ".join(invalid))
    with_tags = [p for p in pages if p.facts.hreflangs]
    col.pages("hreflang_no_xdefault", "intl", "low",
              [p.final_url for p in with_tags if not any(c.lower() == "x-default" for c, _ in p.facts.hreflangs)], total)
    col.pages("hreflang_no_self", "intl", "low",
              [p.final_url for p in with_tags
               if normalize_url(p.final_url) not in {normalize_url(h) for _, h in p.facts.hreflangs}], total)
    by_url = {normalize_url(p.final_url): p for p in with_tags}
    not_recip = []
    for p in with_tags:
        me = normalize_url(p.final_url)
        for _, href in p.facts.hreflangs:
            other = by_url.get(normalize_url(href))
            if other is None or other is p:
                continue
            if me not in {normalize_url(h) for _, h in other.facts.hreflangs}:
                not_recip.append(p.final_url)
                break
    col.pages("hreflang_not_reciprocal", "intl", "medium", not_recip, total)


def _schema_nodes(pages: List[PageResult]):
    for p in pages:
        for data in p.facts.jsonld:
            for node in iter_schema_nodes(data):
                yield p, node


def _check_schema(result: AuditResult, col: _Collector) -> None:
    pages = [p for p in result.pages if p.facts and not p.noindex]
    total = len(pages)
    types = sorted({t for p in pages for t in p.facts.schema_types})
    if not types:
        col.site("jsonld_missing", "schema", "medium")
    else:
        col.ok("jsonld_ok", "schema", types=", ".join(types[:12]))
    col.pages("jsonld_errors", "schema", "medium", [p.final_url for p in pages if p.facts.jsonld_errors], total)
    home = pages[0] if pages and pages[0].source == "home" else None
    org_types = {"Organization", "LocalBusiness", "Corporation", "ProfessionalService", "Store",
                 "OnlineStore", "ManufacturingBusiness"}
    if home is not None:
        if org_types & set(home.facts.schema_types) or any(t.endswith("Business") for t in home.facts.schema_types):
            col.ok("org_schema_ok", "schema")
        else:
            col.site("org_schema_missing", "schema", "medium", urls=[home.final_url])
    products = [p for p in pages if is_product_page(p)]
    col.pages("product_schema_missing", "schema", "low",
              [p.final_url for p in products if not {"Product", "ProductGroup"} & set(p.facts.schema_types)], total)
    inner = [p for p in pages if p.source != "home" and not _is_language_root(p.final_url)]
    if types:  # only nag about breadcrumbs once the site uses structured data at all
        col.pages("breadcrumb_missing", "schema", "low",
                  [p.final_url for p in inner if "BreadcrumbList" not in p.facts.schema_types], total)
    col.pages("og_missing", "schema", "low",
              [p.final_url for p in pages if "og:title" not in p.facts.meta and "og:image" not in p.facts.meta], total)


def _check_geo(result: AuditResult, col: _Collector) -> None:
    pages = [p for p in result.pages if p.facts and not p.noindex]
    total = len(pages)
    js = [p.final_url for p in pages if p.facts.words < 60 and p.facts.scripts >= 3]
    if js:
        col.pages("js_rendered", "geo", "high", js, total)
    elif pages:
        col.ok("server_rendered_ok", "geo")
    has_faq = any("FAQPage" in p.facts.schema_types or "QAPage" in p.facts.schema_types for p in pages) or \
        sum(1 for p in pages for h in p.facts.headings["h2"] + p.facts.headings["h3"] if h.strip().endswith(("?", "？"))) >= 3
    if has_faq:
        col.ok("faq_ok", "geo")
    elif pages:
        col.site("faq_missing", "geo", "low")
    orgs = [n for _, n in _schema_nodes(pages)
            if isinstance(n.get("@type"), str) and (n["@type"] in ("Organization", "Corporation") or n["@type"].endswith("Business"))]
    if orgs and not any(n.get("sameAs") for n in orgs):
        col.site("org_sameas_missing", "geo", "low")


def _check_b2b(result: AuditResult, col: _Collector, home_facts: PageFacts) -> None:
    pages = [p for p in result.pages if p.facts]
    contact_links = [l for l in home_facts.links
                     if CONTACT_PATH_RE.search(urlsplit(l.href).path) or CONTACT_RE.search(l.text)
                     or l.href.lower().startswith("mailto:")]
    if contact_links:
        col.ok("contact_link_ok", "b2b")
    else:
        col.site("contact_link_missing", "b2b", "medium")
    if any(p.facts.lead_forms or p.facts.form_iframes for p in pages):
        col.ok("lead_form_ok", "b2b")
    else:
        col.site("lead_form_missing", "b2b", "medium")
    hrefs = [l.href.lower() for l in home_facts.links]
    if not any(h.startswith(("tel:", "mailto:")) or "wa.me" in h or "whatsapp" in h for h in hrefs):
        col.site("direct_contact_missing", "b2b", "low")
    all_hrefs = [l.href.lower() for p in pages for l in p.facts.links]
    if any("wa.me/" in h or "whatsapp" in h for h in all_hrefs):
        col.ok("whatsapp_ok", "b2b")
    else:
        col.site("whatsapp_missing", "b2b", "info")
    nodes = [n for _, n in _schema_nodes(pages)]
    if nodes and not any(n.get("address") or n.get("telephone") for n in nodes):
        col.site("nap_schema_missing", "b2b", "low")
    products = [p for p in pages if p.ok and not p.noindex and is_product_page(p)]
    if products:
        col.pages("product_specs_missing", "b2b", "low",
                  [p.final_url for p in products if not p.facts.tables and not p.facts.definition_lists], len(products))
    elif pages:
        col.site("no_product_pages", "b2b", "info")


def _finish(result: AuditResult, col: _Collector, fetcher: Fetcher) -> AuditResult:
    result.issues = sorted(col.issues, key=lambda i: (SEVERITY_ORDER.index(i.severity), i.category, i.id))
    result.passed = col.passed
    result.requests = fetcher.requests
    scores = {}
    for cat in CATEGORY_WEIGHT:
        penalty = 0.0
        for issue in result.issues:
            if issue.category != cat:
                continue
            weight = SEVERITY_WEIGHT[issue.severity]
            if issue.scope == "page":
                total = max(1, int(issue.params.get("total", 1) or 1))
                weight *= 0.4 + 0.6 * min(1.0, issue.affected / total)
            penalty += weight
        scores[cat] = max(0, round(100 - penalty))
    if any(i.id in ("fetch_failed", "homepage_status") for i in result.issues):
        scores = {k: 0 for k in scores}
    result.scores = scores
    result.score = round(sum(scores[c] * w for c, w in CATEGORY_WEIGHT.items()) / sum(CATEGORY_WEIGHT.values()))
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 75 else "C" if result.score >= 60 \
        else "D" if result.score >= 40 else "F"
    return result


__all__ = ["run_audit", "AuditResult", "Issue", "Passed", "PageResult", "normalize_url"]
