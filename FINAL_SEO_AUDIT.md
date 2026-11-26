# iHujjat — Yakuniy texnik SEO audit

> 2026-11-26. Barcha natijalar haqiqatda tekshirilgan (`tests/test_seo.py` — 10 test, jonli serverda to‘liq sitemap crawl).
> Indekslanish va pozitsiyalar **tasdiqlanmagan** — buning uchun domen va Search Console/Yandex Webmaster kerak.
> SEO_STRATEGY.md va GOOGLE_SEARCH_CONSOLE_SETUP.md saqlangan; bu hujjat yakuniy holatni qayd etadi.

## 1. Sitemap: nega 738 edi va endi 717

| Tarkib | Oldin | Hozir | Izoh |
|---|---|---|---|
| Bosh sahifa | 1 | 1 | |
| Katalog | 1 | 1 | |
| Bo‘lim sahifalari | 68 | **47** | 1–2 hujjatli **21 bo‘lim** — amalda hujjat sahifasining takrori (thin content) → `noindex, follow`, sitemap'dan chiqarildi |
| Hujjat (studiya) | 668 | 668 | 670 tadan 2 tasining shabloni yo‘q (`ready=false`) — ular `noindex`, sitemap'da yo‘q |
| **Jami** | 738 | **717** | |

Crawl natijasi (jonli server, 717 URL): **hammasi 200**, hammasi `index`, har birining canonical'i aynan sitemap URL'i,
takroriy URL **0**, takroriy sarlavha **0**. Shaxsiy URL **0**.

`lastmod` **olib tashlandi**: oldin har URL uchun "bugungi sana" yozilardi — bu yolg‘on signal (Google bunday lastmod'ga ishonmay qo‘yadi).
Shablonlarning haqiqiy o‘zgarish sanasi saqlanmaydi, shuning uchun to‘g‘ri yo‘l — lastmod bermaslik. `priority` ham olib tashlandi (Google e'tiborsiz qoldiradi).

## 2. Status kodlari

| Holat | Kod | Tekshirildi |
|---|---|---|
| Ommaviy sahifa | 200 | ✅ |
| Mavjud bo‘lmagan sahifa / hujjat / bo‘lim | **404** (soft-404 emas) | ✅ |
| `/catalog/`, `/studio/2703/`, `/index.html` (takroriy URL) | **301** → kanonik | ✅ (yangi) |
| HTTP → HTTPS | 301/308 — proksi (Caddy avtomatik; nginx konfiguratsiyasida bor) | domen bilan tekshiriladi |
| Shaxsiy API (mehmon) | 401 | ✅ |
| Soxta sessiya | 401 | ✅ |
| Boshqa saytdan yozuv (CSRF) | 403 | ✅ |
| Shaxsiy sahifa (`/profile` va h.k.) | 200 + `noindex, nofollow`, mazmunsiz (kirish taklifi) | ✅ |

## 3. Metadata (har ommaviy sahifa)

Noyob `<title>` va description · canonical (`PUBLIC_URL`) · `og:title/description/image/url/locale=uz_UZ`, 1200×630 rasm ·
`twitter:card=summary_large_image` · `robots` meta + `X-Robots-Tag` · `<html lang="uz">` · bitta H1 (studiyada ko‘rinishdagi hujjat
sarlavhasi H2 ga tushirildi) · SPA o‘tishlarida `useSeo` bilan sinxron.

| Sahifa turi | robots |
|---|---|
| Bosh, katalog, ≥3 hujjatli bo‘lim, hujjat | `index, follow, max-image-preview:large, max-snippet:-1` |
| 1–2 hujjatli bo‘lim; qidiruv/saralash/2+ sahifa | `noindex, follow` |
| Kabinet, boshqaruv, maxsus bo‘lim, FinCo media, 404 | `noindex, nofollow` |
| `/api/*` | `X-Robots-Tag: noindex, nofollow` |

Lighthouse SEO: ommaviy sahifalar **100** (mobil va desktop). `/profile` — 63: ataylab `noindex` (Lighthouse buni "bloklangan" deb ballni tushiradi — shaxsiy sahifa uchun bu to‘g‘ri xatti-harakat).

## 4. robots.txt

```
User-agent: *
Allow: /
Disallow: /api/
Sitemap: https://<PUBLIC_URL>/sitemap.xml
```
Shaxsiy sahifalar ataylab bloklanmaydi (aks holda Google `noindex` ni ko‘ra olmaydi). Himoya — backend avtorizatsiyasi (401/404), robots.txt emas.

## 5. Strukturali ma'lumot

`Organization`, `WebSite` (+ `SearchAction`), `WebApplication` (bosh); `BreadcrumbList` (katalog, bo‘lim, hujjat). JSON yaroqliligi,
BreadcrumbList pozitsiyalari va to‘qilgan maydonlar (`aggregateRating`, `review`, `award`, …) yo‘qligi test bilan tekshiriladi.
Narx `Offer` qo‘shilmadi (Ucoin ichki birlik; noto‘g‘ri talqin xavfi). `FAQPage` — sahifada matn bor, schema yo‘q (Google cheklovi).

## 6. Maxfiylik

Public HTML, metadata, JSON-LD va sitemap'da sessiya, Telegram ID, email, owner ma'lumoti yo‘q (jonli tekshiruv: 0 ta mos kelish).
Shaxsiy hujjatlarning ommaviy URL'i yo‘q; yuklash faqat sessiya + egasi tekshiruvi bilan.

## 7. Kalit so‘zlar va qidiruv niyati (yangilanish)

SEO_STRATEGY.md dagi xarita amalda: bosh sahifa — umumiy/brend; katalog — "hujjat shablonlari"; ≥3 hujjatli bo‘limlar — turkum
so‘rovlari ("shartnoma namunalari", "buyruq namunasi"); hujjat sahifalari — aniq long-tail ("ijara shartnomasi namunasi word").
"Elektron hujjat aylanishi" ataylab nishonga olinmaydi (mahsulot bu funksiyani bermaydi). Qidiruv hajmlari o‘lchanmagan — ishga
tushgach Search Console va Yandex Wordstat bilan tasdiqlanadi.

## 8. Google / Yandex — qo‘lda bajariladigan qadamlar

GOOGLE_SEARCH_CONSOLE_SETUP.md (Google + Yandex Webmaster): domen tasdiqlash (DNS TXT), sitemap yuborish, URL Inspection,
Pages/Performance/Core Web Vitals monitoringi, crawl xatolari. Shart: domen, HTTPS, `PUBLIC_URL`.
