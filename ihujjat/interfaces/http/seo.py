"""Server tomonidagi SEO: har bir URL uchun to‘g‘ri <head>, status kodi, indekslash qoidasi va
JavaScriptsiz o‘qiladigan (prerender) asosiy mazmun; robots.txt va sitemap.xml.

Tamoyillar
* Faqat OMMAVIY katalog ma'lumoti ishlatiladi (shablon nomlari, bo‘limlar). Foydalanuvchi,
  hujjat yoki sessiyaga oid hech narsa HTML, metadata, JSON-LD yoki sitemap'ga tushmaydi.
* Shaxsiy sahifalar (kabinet, boshqaruv, maxsus bo‘lim) `noindex, nofollow` — lekin ular
  baribir backend avtorizatsiyasi bilan himoyalangan; robots.txt himoya vositasi EMAS.
* Mavjud bo‘lmagan sahifa — haqiqiy 404 (soft-404 emas).
* React ilova yuklanganda prerender mazmunini o‘zi almashtiradi (bir xil ma'lumot — cloaking emas).
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from typing import Callable
from ...infrastructure.pricing import FREE_DOCUMENTS

SITE = "iHujjat"
DEFAULT_DESC = ("Rasmiy yuridik hujjat shablonlari: shartnoma, ariza, buyruq va ishonchnomalarni onlayn "
                "to‘ldiring, jonli ko‘ring va Word (.docx) faylini oling.")
SECTION_TEXT = {
    "contracts": "oldi-sotdi, ijara, xizmat ko‘rsatish, pudrat va boshqa shartnomalar",
    "applications": "yuridik va jismoniy shaxslar arizalari, bolalarga oid arizalar va iltimosnomalar",
    "personnel": "kadrlar hujjatlari: ishga qabul qilish buyruqlari, bildirishnomalar, dalolatnomalar",
    "notarial": "notarial hujjatlar: meros, ishonchnoma va ro‘yxatga olish",
    "court": "sudga oid hujjatlar: da’vo arizalari va iltimosnomalar",
    "corporate": "korporativ hujjatlar: ta’sischilar qarorlari va bayonnomalar",
}
PRIVATE = ("/profile", "/admin", "/archive", "/companies", "/wallet", "/special")
NOINDEX_PREFIX = ("/media/",)        # FinCo ichki media studiyasi — mahsulotning ommaviy qismi emas
ROBOTS_PRIVATE = "noindex, nofollow"
ROBOTS_PUBLIC = "index, follow, max-image-preview:large, max-snippet:-1"
# 1–2 hujjatli bo‘lim sahifasi deyarli hujjat sahifasining takrori (thin content): indekslanmaydi,
# lekin havolalari kuzatiladi; hujjatlarning o‘zi indekslanadi.
MIN_SECTION_DOCS = 3


def section_indexable(node: dict) -> bool:
    return node["count"] >= MIN_SECTION_DOCS


@dataclass
class Page:
    status: int = 200
    title: str = f"{SITE} — yuridik hujjat shablonlari onlayn"
    description: str = DEFAULT_DESC
    canonical: str | None = None
    robots: str = ROBOTS_PUBLIC
    og_type: str = "website"
    jsonld: list[dict] = field(default_factory=list)
    body: str = ""


def _e(text: str) -> str:
    return html.escape(text or "", quote=True)


def _clip(text: str, limit: int = 158) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


class SeoRenderer:
    def __init__(self, catalog, public_url: Callable[[], str] | str = "", bot_username: Callable[[], str] = lambda: ""):
        self._catalog = catalog
        self._public = public_url if callable(public_url) else (lambda: public_url)
        self._bot = bot_username

    # ------------------------------------------------------------------ manzil
    def origin(self, host: str, secure: bool) -> str:
        configured = (self._public() or "").rstrip("/")
        if configured:
            return configured           # HTTPS kanonik domen (PUBLIC_URL)
        return f"{'https' if secure else 'http'}://{host or 'localhost'}"

    # ------------------------------------------------------------------ sahifalar
    def page(self, path: str, query: dict[str, list[str]], origin: str) -> Page:
        path = path.rstrip("/") or "/"
        if path == "/":
            return self._home(origin)
        if path == "/catalog":
            return self._catalog_page(query, origin)
        match = re.fullmatch(r"/studio/([A-Za-z0-9_]{1,40})", path)
        if match:
            return self._studio(match[1], origin)
        if path.startswith(PRIVATE) and (path in PRIVATE or path.startswith(tuple(p + "/" for p in PRIVATE))):
            return Page(title=f"Kabinet — {SITE}", robots=ROBOTS_PRIVATE,
                        body="<h1>Shaxsiy kabinet</h1><p>Bu bo‘lim faqat Telegram orqali kirgan foydalanuvchilar uchun.</p>")
        if path.startswith(NOINDEX_PREFIX):
            return Page(title=f"FinCo media — {SITE}", robots=ROBOTS_PRIVATE)
        return Page(status=404, title=f"Sahifa topilmadi — {SITE}", robots=ROBOTS_PRIVATE,
                    body='<h1>Sahifa topilmadi</h1><p><a href="/">Bosh sahifa</a> · <a href="/catalog">Hujjatlar katalogi</a></p>')

    def _tree(self) -> tuple[dict, dict]:
        tree = self._catalog.tree()
        return tree, {n["id"]: n for n in tree["nodes"]}

    def _home(self, origin: str) -> Page:
        tree, nodes = self._tree()
        total = tree["total"]
        sections = "".join(
            f'<li><a href="/catalog?node={_e(r)}">{_e(nodes[r]["title"])}</a> — {nodes[r]["count"]} ta shablon</li>'
            for r in tree["roots"])
        featured = "".join(
            f'<li><a href="/studio/{_e(d)}">{_e(self._catalog.get(d).title)}</a></li>' for d in tree["featured"])
        # Matn React ilovadagi hero bilan bir xil (yuklanganda LCP elementi o‘zgarmasin).
        body = (f"<h1>Har qanday yuridik hujjat — <em>3 daqiqada</em></h1>"
                f"<p>{total} ta rasmiy shablon: shartnoma, ariza, buyruq va ishonchnomalarni tanlang, firmangiz rekvizitlarini "
                f"bir bosishda qo‘ying, jonli ko‘rinishda tekshiring va tayyor Word faylni oling.</p>"
                f"<h2>Hujjat bo‘limlari</h2><ul>{sections}</ul><h2>Ommabop hujjatlar</h2><ul>{featured}</ul>")
        search = {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": origin + "/catalog?q={search_term_string}"},
                  "query-input": "required name=search_term_string"}
        graph = [
            {"@type": "Organization", "@id": origin + "/#org", "name": SITE, "url": origin + "/",
             "logo": origin + "/icon-512.png", **({"sameAs": [f"https://t.me/{self._bot()}"]} if self._bot() else {})},
            {"@type": "WebSite", "@id": origin + "/#website", "name": SITE, "url": origin + "/", "inLanguage": "uz",
             "publisher": {"@id": origin + "/#org"}, "potentialAction": search},
            {"@type": "WebApplication", "name": SITE, "url": origin + "/", "applicationCategory": "BusinessApplication",
             "operatingSystem": "Web, Telegram", "inLanguage": "uz",
             "description": DEFAULT_DESC, "publisher": {"@id": origin + "/#org"}},
        ]
        return Page(title=f"{SITE} — shartnoma, ariza va buyruq shablonlari onlayn | Word",
                    description=_clip(f"{total} ta rasmiy yuridik hujjat shabloni: shartnoma, ariza, buyruq, ishonchnoma. "
                                      "Onlayn to‘ldiring, firma rekvizitlarini bir bosishda qo‘ying va Word faylini oling. "
                                      f"{FREE_DOCUMENTS} ta hujjat bepul."),
                    canonical=origin + "/", jsonld=[{"@context": "https://schema.org", "@graph": graph}], body=body)

    def _catalog_page(self, query: dict[str, list[str]], origin: str) -> Page:
        tree, nodes = self._tree()
        node = (query.get("node") or [""])[0]
        page_no = (query.get("page") or ["1"])[0]
        # qidiruv, saralash va 2+ sahifalar: noindex (takroriy/cheksiz URL), havolalar esa kuzatiladi
        searched = bool((query.get("q") or [""])[0].strip() or (query.get("sort") or [""])[0] or page_no not in {"", "1"})
        if node and node not in nodes:
            return Page(status=404, title=f"Bo‘lim topilmadi — {SITE}", robots=ROBOTS_PRIVATE,
                        body='<h1>Bo‘lim topilmadi</h1><p><a href="/catalog">Barcha hujjatlar</a></p>')
        crumbs = [("Bosh sahifa", origin + "/"), ("Hujjatlar katalogi", origin + "/catalog")]
        if node:
            n = nodes[node]
            chain, cur = [], n
            while cur:
                chain.append(cur)
                cur = nodes.get(cur["parent"]) if cur["parent"] else None
            for c in reversed(chain):
                crumbs.append((c["title"], f"{origin}/catalog?node={c['id']}"))
            root = chain[-1]["id"]
            docs = self._catalog.search(node=node, limit=60)["items"]
            title = f"{n['title']} — {n['count']} ta namuna va shablon | {SITE}"
            desc = _clip(f"{n['title']}: {n['count']} ta rasmiy shablon. {SECTION_TEXT.get(root, '').capitalize()}. "
                         "Onlayn to‘ldiring va Word faylini oling.")
            h1 = n["title"]
            children = "".join(f'<li><a href="/catalog?node={_e(c)}">{_e(nodes[c]["title"])}</a></li>'
                               for c in n["children"] if c in nodes)
        else:
            docs = self._catalog.search(limit=60)["items"]
            title = f"Yuridik hujjatlar katalogi — {tree['total']} ta shablon | {SITE}"
            desc = _clip(f"{tree['total']} ta rasmiy yuridik hujjat shabloni bo‘limlar bo‘yicha: shartnomalar, arizalar, "
                         "kadrlar hujjatlari, notarial, sud va korporativ hujjatlar.")
            h1 = "Yuridik hujjatlar katalogi"
            children = "".join(f'<li><a href="/catalog?node={_e(r)}">{_e(nodes[r]["title"])}</a></li>' for r in tree["roots"])
        links = "".join(f'<li><a href="/studio/{_e(d["id"])}">{_e(d["title"])}</a></li>' for d in docs)
        canonical = origin + "/catalog" + (f"?node={node}" if node else "")
        body = (f"<h1>{_e(h1)}</h1><p>{_e(desc)}</p>"
                + (f"<h2>Bo‘limlar</h2><ul>{children}</ul>" if children else "")
                + f"<h2>Hujjatlar</h2><ul>{links}</ul>")
        return Page(title=title, description=desc, canonical=canonical,
                    # qidiruv natijalari indekslanmaydi (cheksiz URL), lekin havolalar kuzatiladi
                    robots="noindex, follow" if searched or (node and not section_indexable(nodes[node])) else ROBOTS_PUBLIC,
                    jsonld=[_breadcrumbs(crumbs)], body=body)

    def _studio(self, doc_id: str, origin: str) -> Page:
        if doc_id.startswith("sp_"):
            return Page(title=f"Maxsus bo‘lim — {SITE}", robots=ROBOTS_PRIVATE,
                        body="<h1>Maxsus bo‘lim</h1><p>Faqat ruxsat berilgan hamkorlar uchun.</p>")
        try:
            doc = self._catalog.get(doc_id)
        except Exception:
            return Page(status=404, title=f"Hujjat topilmadi — {SITE}", robots=ROBOTS_PRIVATE,
                        body='<h1>Hujjat topilmadi</h1><p><a href="/catalog">Hujjatlar katalogi</a></p>')
        _tree, nodes = self._tree()
        chain, cur = [], nodes.get(doc.node)
        while cur:
            chain.append(cur)
            cur = nodes.get(cur["parent"]) if cur["parent"] else None
        crumbs = [("Bosh sahifa", origin + "/"), ("Hujjatlar katalogi", origin + "/catalog")]
        crumbs += [(c["title"], f"{origin}/catalog?node={c['id']}") for c in reversed(chain)]
        crumbs.append((doc.title, f"{origin}/studio/{doc.id}"))
        section = chain[0]["title"] if chain else "Hujjatlar"
        fields = f"{doc.fields_count} ta maydon" if doc.fields_count else "maydonlar"
        desc = _clip(f"{doc.title} namunasi ({section}): {fields}ni onlayn to‘ldiring, jonli ko‘rinishda tekshiring va "
                     "tayyor Word (.docx) faylini yuklab oling. Firma rekvizitlari bir bosishda.")
        related = [d for d in self._catalog.search(node=doc.node, limit=13)["items"] if d["id"] != doc.id][:12]
        body = (f"<h1>{_e(doc.title)}</h1>"
                + (f"<p lang=\"uz-Cyrl\">{_e(doc.original_title)}</p>" if doc.original_title != doc.title else "")
                + f"<p>{_e(desc)}</p>"
                + f'<p>Bo‘lim: <a href="/catalog?node={_e(doc.node)}">{_e(section)}</a>'
                + (f' · Manba: <a href="{_e(doc.source)}" rel="nofollow noopener">yurxizmat.uz</a>' if doc.source else "")
                + "</p>"
                + ("<h2>Shu bo‘limdagi boshqa hujjatlar</h2><ul>"
                   + "".join(f'<li><a href="/studio/{_e(d["id"])}">{_e(d["title"])}</a></li>' for d in related) + "</ul>"
                   if related else ""))
        return Page(title=f"{doc.title} — namuna va Word | {SITE}", description=desc,
                    canonical=f"{origin}/studio/{doc.id}", og_type="article",
                    robots=ROBOTS_PUBLIC if doc.ready else "noindex, follow",
                    jsonld=[_breadcrumbs(crumbs)], body=body)

    # ------------------------------------------------------------------ HTML
    def render(self, template: str, page: Page, origin: str) -> str:
        head = [
            f"<title>{_e(page.title)}</title>",
            f'<meta name="description" content="{_e(page.description)}" />',
            f'<meta name="robots" content="{_e(page.robots)}" />',
        ]
        if page.canonical:
            head.append(f'<link rel="canonical" href="{_e(page.canonical)}" />')
        if page.robots.startswith("index"):
            image = origin + "/og-image.png"
            head += [
                f'<meta property="og:type" content="{page.og_type}" />',
                f'<meta property="og:site_name" content="{SITE}" />',
                '<meta property="og:locale" content="uz_UZ" />',
                f'<meta property="og:title" content="{_e(page.title)}" />',
                f'<meta property="og:description" content="{_e(page.description)}" />',
                f'<meta property="og:url" content="{_e(page.canonical or origin)}" />',
                f'<meta property="og:image" content="{_e(image)}" />',
                '<meta property="og:image:width" content="1200" /><meta property="og:image:height" content="630" />',
                '<meta name="twitter:card" content="summary_large_image" />',
                f'<meta name="twitter:title" content="{_e(page.title)}" />',
                f'<meta name="twitter:description" content="{_e(page.description)}" />',
                f'<meta name="twitter:image" content="{_e(image)}" />',
            ]
            for block in page.jsonld:
                data = json.dumps(block, ensure_ascii=False).replace("<", "\\u003c")
                head.append(f'<script type="application/ld+json">{data}</script>')
        out = re.sub(r"<title>.*?</title>", "", template, count=1, flags=re.S)
        out = re.sub(r'<meta name="description"[^>]*>', "", out, count=1)
        out = out.replace("</head>", "    " + "\n    ".join(head) + "\n  </head>", 1)
        if page.body:
            out = out.replace('<div id="root"></div>',
                              f'<div id="root"><main class="ssr" data-ssr>{page.body}</main></div>', 1)
        return out

    # ------------------------------------------------------------------ robots / sitemap
    def robots_txt(self, origin: str) -> str:
        return "\n".join([
            "# iHujjat — ommaviy sahifalar indekslanadi; shaxsiy bo‘limlar backend avtorizatsiyasi bilan himoyalangan.",
            "User-agent: *",
            "Allow: /",
            # Shaxsiy sahifalar bu yerda bloklanMAYDI: Google ularning `noindex` sarlavhasini ko‘rishi kerak.
            # Ular baribir backend avtorizatsiyasi bilan himoyalangan (robots.txt himoya emas).
            "Disallow: /api/",
            "",
            f"Sitemap: {origin}/sitemap.xml",
            "",
        ])

    def sitemap_xml(self, origin: str) -> str:
        """Faqat indekslanadigan, kanonik, 200 qaytaradigan URL'lar.

        `lastmod` ataylab yo‘q: shablonlarning haqiqiy o‘zgarish sanasi saqlanmaydi, "bugungi sana" esa
        yolg‘on signal bo‘lardi (Google bunday lastmod'ga ishonmay qo‘yadi). `priority` — Google e'tiborsiz qoldiradi.
        """
        _tree, nodes = self._tree()
        urls = [origin + "/", origin + "/catalog"]
        urls += [f"{origin}/catalog?node={n}" for n, node in nodes.items() if section_indexable(node)]
        urls += [f"{origin}/studio/{d.id}" for d in self._catalog.all_documents() if d.ready]
        items = "".join(f"<url><loc>{html.escape(u)}</loc></url>" for u in urls)
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>\n')


def _breadcrumbs(items: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": name, "item": url}
                                for i, (name, url) in enumerate(items)]}
