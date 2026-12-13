"""Audit a small fake website served on 127.0.0.1 with known problems planted in it."""

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from seo_geo_audit import __version__
from seo_geo_audit.audit import run_audit
from seo_geo_audit.cli import main
from seo_geo_audit.fetch import Fetcher
from seo_geo_audit.report import render_json, render_markdown, render_text

HOME = """<!doctype html><html><head><title>Acme Coil Feeders | Acme</title>
<meta name="description" content="Acme builds NC servo feeders, decoilers and straighteners for stamping lines worldwide.">
<link rel="canonical" href="{base}/"></head><body>
<h1>Welcome to our world</h1>
<img src="/no-alt.jpg"><img src="/product.jpg" alt="" width="400"><noscript><img src="/product.jpg" alt=""></noscript>
<a href="/contact-us/">Contact us</a> <a href="/products/nc-servo-feeder/">NC servo feeder</a>
<p>{words}</p></body></html>"""

CONTACT = """<!doctype html><html lang="en"><head><title>Contact Acme | Acme</title>
<meta name="viewport" content="width=device-width"></head><body><h1>Contact Acme coil feeders</h1>
<form><input type="email" name="email"><textarea name="message"></textarea></form></body></html>"""

PRODUCT = """<!doctype html><html lang="en"><head><title>NC Servo Feeder | Acme</title></head>
<body><h1>NC servo feeder</h1><p>{words}</p></body></html>"""

SPANISH = """<!doctype html><html lang="es"><head><title>Alimentadores | Acme</title>
<meta name="robots" content="noindex"></head><body><h1>Alimentadores</h1><p>{words}</p></body></html>"""

ROBOTS = """User-agent: *
Allow: /

User-agent: GPTBot
Disallow: /

User-agent: OAI-SearchBot
Disallow: /

Sitemap: {base}/sitemap.xml
"""

INDEX = """<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>{base}/sitemap-pages.xml</loc></sitemap></sitemapindex>"""

PAGES = """<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>{base}/</loc></url><url><loc>{base}/contact-us/</loc></url>
<url><loc>{base}/products/nc-servo-feeder/</loc></url><url><loc>{base}/es/</loc></url>
<url><loc>{base}/old-page</loc></url><url><loc>{base}/missing</loc></url></urlset>"""

WORDS = " ".join(["feeder"] * 400)


def make_handler(base_holder):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            base = base_holder["base"]
            routes = {
                "/": ("text/html", HOME.format(base=base, words=WORDS)),
                "/contact-us/": ("text/html", CONTACT),
                "/products/nc-servo-feeder/": ("text/html", PRODUCT.format(words=WORDS)),
                "/es/": ("text/html", SPANISH.format(words=WORDS)),
                "/robots.txt": ("text/plain", ROBOTS.format(base=base)),
                "/sitemap.xml": ("application/xml", INDEX.format(base=base)),
                "/sitemap-pages.xml": ("application/xml", PAGES.format(base=base)),
            }
            if self.path == "/old-page":
                self.send_response(301)
                self.send_header("Location", "/")
                self.end_headers()
                return
            if self.path not in routes:
                self.send_response(404)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><body>not found</body></html>")
                return
            ctype, body = routes[self.path]
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return Handler


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        holder = {}
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(holder))
        cls.base = holder["base"] = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.result = run_audit(cls.base + "/", max_pages=10, fetcher=Fetcher(user_agent="test", delay=0, timeout=5))
        cls.ids = {i.id: i for i in cls.result.issues}
        cls.passed = {p.id for p in cls.result.passed}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_planted_problems_are_found(self):
        expected = {
            "ai_search_blocked", "ai_training_blocked", "page_errors", "sitemap_bad_urls", "noindex",
            "img_alt_missing", "img_alt_empty", "viewport_missing", "hreflang_missing_multilang",
            "jsonld_missing", "llms_txt_missing", "product_specs_missing", "h1_title_mismatch", "lang_missing",
        }
        self.assertTrue(expected <= set(self.ids), sorted(expected - set(self.ids)))

    def test_no_false_alarms(self):
        for unexpected in ("robots_blocks_all", "search_bot_blocked", "sitemap_missing", "robots_missing",
                           "lead_form_missing", "contact_link_missing", "fetch_failed", "no_https", "thin_content"):
            self.assertNotIn(unexpected, self.ids)

    def test_details(self):
        self.assertIn("OAI-SearchBot", self.ids["ai_search_blocked"].params["bots"])
        self.assertEqual(self.ids["img_alt_empty"].params["count"], 1)  # noscript duplicate ignored
        self.assertEqual(self.ids["page_errors"].affected, 1)
        self.assertEqual(self.ids["sitemap_bad_urls"].affected, 2)
        self.assertIn("es", self.ids["hreflang_missing_multilang"].params["langs"])
        self.assertTrue({"robots_ok", "sitemap_ok", "lead_form_ok", "contact_link_ok"} <= self.passed)
        self.assertEqual(self.result.sitemap_urls, 6)

    def test_scores(self):
        self.assertTrue(0 < self.result.score < 100)
        self.assertEqual(set(self.result.scores), {"crawl", "onpage", "geo", "schema", "intl", "b2b"})

    def test_renderers(self):
        for lang in ("en", "zh"):
            md = render_markdown(self.result, lang)
            self.assertIn(self.base, md)
            self.assertIn(__version__, md)
            self.assertIn(self.base, render_text(self.result, lang))
            data = json.loads(render_json(self.result, lang))
            self.assertEqual(data["score"], self.result.score)
            self.assertTrue(all(i["title"] and i["fix"] for i in data["issues"]))
        self.assertIn("没有结构化数据", render_markdown(self.result, "zh"))

    def test_cli_writes_report_and_fail_under(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "r.json")
            code = main([self.base, "-f", "json", "-o", out, "-q", "--delay", "0", "--fail-under", "101"])
            self.assertEqual(code, 1)
            with open(out, encoding="utf-8") as fh:
                self.assertIn("issues", json.load(fh))
            self.assertEqual(main([self.base, "-q", "--delay", "0", "-o", out, "--fail-under", "0"]), 0)

    def test_unreachable_site(self):
        result = run_audit("http://127.0.0.1:9/", fetcher=Fetcher(user_agent="t", delay=0, timeout=2))
        self.assertEqual(result.issues[0].id, "fetch_failed")
        self.assertEqual(result.score, 0)


if __name__ == "__main__":
    unittest.main()
