import gzip
import unittest

from seo_geo_audit.audit import CONTACT_PATH_RE, normalize_url
from seo_geo_audit.parse import count_words, parse_html
from seo_geo_audit.robots import bot_access, parse_robots, path_allowed
from seo_geo_audit.sitemap import parse_sitemap


class RobotsTests(unittest.TestCase):
    def test_longest_match_wins_and_allow_wins_ties(self):
        rules = [(False, "/private"), (True, "/private/public"), (False, "/x"), (True, "/x")]
        self.assertFalse(path_allowed(rules, "/private/secret"))
        self.assertTrue(path_allowed(rules, "/private/public/page"))
        self.assertTrue(path_allowed(rules, "/x"))

    def test_wildcards(self):
        rules = [(False, "/*.pdf$"), (False, "/tmp*")]
        self.assertFalse(path_allowed(rules, "/files/a.pdf"))
        self.assertTrue(path_allowed(rules, "/files/a.pdf?x=1"))
        self.assertFalse(path_allowed(rules, "/tmpfiles"))

    def test_empty_disallow_allows_everything(self):
        self.assertTrue(path_allowed([(False, "")], "/anything"))

    def test_groups_and_explicit_bots(self):
        robots = parse_robots(
            "User-agent: *\nDisallow: /admin\n\n"
            "User-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n\n"
            "Sitemap: https://example.com/sitemap.xml\n"
        )
        self.assertEqual(robots.sitemaps, ["https://example.com/sitemap.xml"])
        self.assertEqual(robots.is_allowed("GPTBot", "/"), (False, True))
        self.assertEqual(robots.is_allowed("ccbot", "/"), (False, True))
        self.assertEqual(robots.is_allowed("Googlebot", "/"), (True, False))
        self.assertEqual(robots.is_allowed("Googlebot", "/admin/x"), (False, False))
        rows = {r["bot"]: r for r in bot_access(robots)}
        self.assertFalse(rows["GPTBot"]["allowed"])
        self.assertTrue(rows["OAI-SearchBot"]["allowed"])

    def test_no_robots_means_everything_allowed(self):
        self.assertTrue(all(r["allowed"] for r in bot_access(None)))


class SitemapTests(unittest.TestCase):
    def test_urlset_ignores_image_locs(self):
        xml = (b'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               b'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
               b'<url><loc>https://a.com/</loc><image:image><image:loc>https://a.com/i.jpg</image:loc></image:image></url>'
               b'<url><loc>https://a.com/b</loc></url></urlset>')
        self.assertEqual(parse_sitemap(xml), ("urlset", ["https://a.com/", "https://a.com/b"]))

    def test_index_and_gzip(self):
        xml = b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://a.com/s1.xml</loc></sitemap></sitemapindex>'
        self.assertEqual(parse_sitemap(gzip.compress(xml)), ("index", ["https://a.com/s1.xml"]))

    def test_rss_and_atom_feeds(self):
        rss = b"<rss><channel><link>https://a.com/</link><item><link>https://a.com/p1</link></item></channel></rss>"
        self.assertEqual(parse_sitemap(rss), ("urlset", ["https://a.com/p1"]))
        atom = (b'<feed xmlns="http://www.w3.org/2005/Atom"><link href="https://a.com/"/>'
                b'<entry><link href="https://a.com/e1"/></entry></feed>')
        self.assertEqual(parse_sitemap(atom), ("urlset", ["https://a.com/e1"]))

    def test_rejects_html_and_doctype(self):
        self.assertEqual(parse_sitemap(b"<html><body>404</body></html>")[0], "invalid")
        self.assertEqual(parse_sitemap(b'<!DOCTYPE x [<!ENTITY a "b">]><urlset/>')[0], "invalid")


class ParseTests(unittest.TestCase):
    def test_basic_facts(self):
        html = """<!doctype html><html lang="es"><head><title> Mecanizado CNC | Acme </title>
        <meta name="description" content="Desc"><meta name="robots" content="noindex,follow">
        <link rel="canonical" href="/es/"><link rel="alternate" hreflang="en" href="https://a.com/en/">
        <script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Organization","sameAs":["x"]},{"@type":["Product","Thing"]}]}</script>
        <script type="application/ld+json">{broken</script>
        </head><body><h1>Solicita <span>tu</span><br>presupuesto</h1>
        <img src="/a.jpg"><img src="/b.jpg" alt=""><img src="/icon-x.svg" alt=""><img src="/c.jpg" alt="Coil">
        <img src="data:image/gif;base64,R0l" data-lazy-src="/lazy.jpg" alt="" width="300">
        <noscript><img src="/lazy.jpg" alt=""></noscript>
        <a href="/contacto/">Contacto</a><a href="tel:+34123">Tel</a>
        <form><input type="email" name="email"><textarea name="msg"></textarea></form>
        <iframe src="https://share.hsforms.com/abc"></iframe>
        <table><tr><td>Spec</td></tr></table><p>Hola mundo</p></body></html>"""
        f = parse_html(html, "https://a.com/es/page")
        self.assertEqual(f.lang, "es")
        self.assertEqual(f.title, "Mecanizado CNC | Acme")
        self.assertEqual(f.canonical, "https://a.com/es/")
        self.assertIn("noindex", f.meta_robots())
        self.assertEqual(f.hreflangs, [("en", "https://a.com/en/")])
        self.assertEqual(f.h1, ["Solicita tu presupuesto"])
        self.assertEqual(f.images, 5)  # the <noscript> duplicate is not counted
        self.assertEqual(f.images_missing_alt, ["https://a.com/a.jpg"])
        self.assertEqual(f.images_empty_alt, ["https://a.com/b.jpg", "https://a.com/lazy.jpg"])
        self.assertEqual(f.lead_forms, 1)
        self.assertEqual(f.form_iframes, 1)
        self.assertEqual(f.tables, 1)
        self.assertEqual(f.jsonld_errors, 1)
        self.assertEqual(f.schema_types, ["Organization", "Product", "Thing"])
        self.assertIn("tel:+34123", [l.href for l in f.links])
        self.assertIn("https://a.com/contacto/", [l.href for l in f.links])

    def test_word_count_handles_cjk(self):
        self.assertEqual(count_words("hello world"), 2)
        self.assertEqual(count_words("开卷机送料机"), 3)
        self.assertEqual(count_words("NC 送料机 feeder"), 4)

    def test_never_raises_on_garbage(self):
        f = parse_html("<html><<<>>><title>x</ti", "https://a.com/")
        self.assertIsNotNone(f)


class HelperTests(unittest.TestCase):
    def test_contact_path_regex(self):
        self.assertTrue(CONTACT_PATH_RE.search("/contact-us/"))
        self.assertTrue(CONTACT_PATH_RE.search("/es/contacto"))
        self.assertTrue(CONTACT_PATH_RE.search("/get-a-quote/"))
        self.assertFalse(CONTACT_PATH_RE.search("/copper-contact-strip-roller-feeder/"))

    def test_normalize_url(self):
        self.assertEqual(normalize_url("HTTPS://A.com/x/#frag"), "https://a.com/x")
        self.assertEqual(normalize_url("https://a.com"), "https://a.com/")


if __name__ == "__main__":
    unittest.main()
