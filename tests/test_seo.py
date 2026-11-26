"""Texnik SEO va indekslash xavfsizligi: status kodlari, robots, sitemap, canonical, JSON-LD, gzip.

Asosiy talab: shaxsiy sahifalar va API hech qachon indekslanmaydi, ommaviy HTML/sitemap'da
foydalanuvchi ma'lumoti bo‘lmaydi.
"""
from __future__ import annotations

import gzip
import json
import re
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from xml.dom import minidom

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ihujjat.bootstrap import build_container  # noqa: E402
from ihujjat.config import load_settings  # noqa: E402
from ihujjat.interfaces.http.seo import SeoRenderer  # noqa: E402
from ihujjat.interfaces.http.server import create_server  # noqa: E402

TEMPLATE = """<!doctype html><html lang="uz"><head><meta charset="UTF-8" />
<title>Eski sarlavha</title>
<meta name="description" content="Eski tavsif" />
<script type="module" src="/assets/app.js"></script></head>
<body><div id="root"></div></body></html>"""


class SeoTest(unittest.TestCase):
    PUBLIC = "https://hujjat.example.uz"

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-seo-"))
        dist = cls.tmp / "dist"
        (dist / "assets").mkdir(parents=True)
        (dist / "index.html").write_text(TEMPLATE, encoding="utf-8")
        (dist / "assets" / "app.js").write_text("console.log('x');" * 400, encoding="utf-8")
        settings = load_settings().with_overrides(runtime_dir=cls.tmp / "runtime", static_dir=dist, auth_mode="local",
                                                  bot_token="", user_id=4545, public_url=cls.PUBLIC)
        cls.container = build_container(settings)
        pages = SeoRenderer(cls.container.catalog, settings.public_url, lambda: "ihujjatchibot")
        cls.server = create_server(cls.container.router(), dist, "127.0.0.1", 0, cls.container.auth.resolve, pages)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, path, headers=None):
        req = urllib.request.Request(self.base + path, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def html(self, path):
        status, body, headers = self.get(path)
        return status, body.decode(), headers

    def test_public_pages_indexable_with_canonical_and_jsonld(self):
        titles = set()
        for path, canonical in [("/", "/"), ("/catalog", "/catalog"), ("/catalog?node=contracts", "/catalog?node=contracts"),
                                ("/studio/2703", "/studio/2703")]:
            status, page, headers = self.html(path)
            self.assertEqual(status, 200, path)
            self.assertTrue(headers["X-Robots-Tag"].startswith("index"), path)
            self.assertIn(f'<link rel="canonical" href="{self.PUBLIC}{canonical}" />', page)   # PUBLIC_URL (https) kanonik
            self.assertEqual(page.count("<title>"), 1)
            self.assertNotIn("Eski sarlavha", page)
            self.assertEqual(len(re.findall(r"<h1[\s>]", page)), 1, path)
            self.assertIn('property="og:image"', page)
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
                json.loads(block)          # yaroqli JSON-LD
            titles.add(re.search(r"<title>(.*?)</title>", page).group(1))
        self.assertEqual(len(titles), 4)   # har sahifada noyob sarlavha

    def test_home_structured_data_is_truthful(self):
        _, page, _ = self.html("/")
        graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))["@graph"]
        self.assertEqual({n["@type"] for n in graph}, {"Organization", "WebSite", "WebApplication"})
        text = json.dumps(graph)
        for invented in ("aggregateRating", "review", "award", "numberOfEmployees"):
            self.assertNotIn(invented, text)

    def test_private_and_unknown_routes(self):
        for path in ("/profile", "/admin", "/archive", "/companies", "/wallet", "/special", "/studio/sp_r", "/media/course"):
            status, page, headers = self.html(path)
            self.assertEqual(status, 200, path)
            self.assertEqual(headers["X-Robots-Tag"], "noindex, nofollow", path)
            self.assertIn('<meta name="robots" content="noindex, nofollow" />', page)
            self.assertNotIn('rel="canonical"', page)
            self.assertNotIn("application/ld+json", page)
        for path in ("/nonexistent", "/studio/999999", "/catalog?node=nope"):
            status, _, headers = self.html(path)
            self.assertEqual((status, headers["X-Robots-Tag"]), (404, "noindex, nofollow"), path)   # soft-404 emas

    def test_search_results_not_indexed(self):
        _, page, headers = self.html("/catalog?q=ijara")
        self.assertEqual(headers["X-Robots-Tag"], "noindex, follow")
        self.assertIn(f'href="{self.PUBLIC}/catalog"', page)

    def test_api_never_indexed_and_still_protected(self):
        status, _, headers = self.get("/api/catalog/tree")
        self.assertEqual((status, headers["X-Robots-Tag"]), (200, "noindex, nofollow"))

    def test_robots_and_sitemap(self):
        status, body, _ = self.get("/robots.txt")
        robots = body.decode()
        self.assertEqual(status, 200)
        self.assertIn("Disallow: /api/", robots)
        self.assertIn(f"Sitemap: {self.PUBLIC}/sitemap.xml", robots)
        self.assertNotIn("Disallow: /\n", robots)           # sayt butunlay yopilmagan
        status, body, headers = self.get("/sitemap.xml")
        self.assertEqual(status, 200)
        self.assertIn("xml", headers["Content-Type"])
        urls = [n.firstChild.data for n in minidom.parseString(body).getElementsByTagName("loc")]
        self.assertGreater(len(urls), 600)
        self.assertTrue(all(u.startswith(self.PUBLIC + "/") for u in urls))
        self.assertEqual(len(urls), len(set(urls)))
        private = ("/profile", "/admin", "/archive", "/companies", "/wallet", "/special", "/api", "sp_", "/media")
        self.assertFalse([u for u in urls if any(p in u for p in private)])

    def test_thin_sections_not_indexed_and_not_in_sitemap(self):
        tree = self.container.catalog.tree()
        thin = [n["id"] for n in tree["nodes"] if n["count"] < 3]
        rich = [n["id"] for n in tree["nodes"] if n["count"] >= 3]
        self.assertTrue(thin and rich)
        _, page, headers = self.html(f"/catalog?node={thin[0]}")
        self.assertEqual(headers["X-Robots-Tag"], "noindex, follow")       # havolalar kuzatiladi
        self.assertIn('href="/studio/', page)
        _, _, headers = self.html(f"/catalog?node={rich[0]}")
        self.assertTrue(headers["X-Robots-Tag"].startswith("index"))
        _, body, _ = self.get("/sitemap.xml")
        sitemap = body.decode()
        self.assertNotIn(f"node={thin[0]}<", sitemap)
        self.assertIn(f"node={rich[0]}<", sitemap)
        self.assertNotIn("<lastmod>", sitemap)                             # yolg‘on sana yo‘q

    def test_duplicate_urls_redirect_permanently(self):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        for path, target in [("/catalog/", "/catalog"), ("/catalog/?node=contracts", "/catalog?node=contracts"),
                             ("/index.html", "/"), ("/studio/2703/", "/studio/2703")]:
            try:
                opener.open(self.base + path)
                self.fail(f"redirect kutilgan: {path}")
            except urllib.error.HTTPError as error:
                self.assertEqual((error.code, error.headers["Location"]), (301, target), path)

    def test_prerender_escapes_and_has_no_user_data(self):
        _, page, _ = self.html("/studio/2703")
        body = re.search(r'<main class="ssr" data-ssr>(.*?)</main>', page, re.S).group(1)
        self.assertNotIn("<script", body)
        self.assertNotIn("ih_session", page)

    def test_gzip_for_text_assets(self):
        status, body, headers = self.get("/assets/app.js", {"Accept-Encoding": "gzip"})
        self.assertEqual((status, headers["Content-Encoding"]), (200, "gzip"))
        self.assertIn("immutable", headers["Cache-Control"])
        self.assertTrue(gzip.decompress(body).startswith(b"console.log"))
        _, plain, plain_headers = self.get("/assets/app.js")
        self.assertIsNone(plain_headers.get("Content-Encoding"))
        self.assertGreater(len(plain), len(body))


if __name__ == "__main__":
    unittest.main()
