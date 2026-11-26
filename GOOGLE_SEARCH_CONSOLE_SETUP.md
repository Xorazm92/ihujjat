# Google Search Console — sozlash qo‘llanmasi

> Sayt hali ommaga chiqarilmagan. Quyidagilar domen va HTTPS tayyor bo‘lgach bajariladi.
> Indekslanish yoki pozitsiya kafolatlanmaydi — faqat Search Console'da ko‘rilgan natijaga ishoning.

## 0. Oldindan (bir marta)

1. Domen DNS → server; `deploy/Caddyfile` da domen; HTTPS ochiladi.
2. `.env`: `PUBLIC_URL=https://SIZNING-DOMEN.uz` → `python3 boshqaruv.py restart`.
   Bu canonical, sitemap va robots.txt dagi barcha manzillarni https domenga o‘tkazadi.
3. Tekshiring:
   ```bash
   curl -sI https://DOMEN/ | grep -i x-robots-tag          # index, follow …
   curl -s  https://DOMEN/robots.txt                        # Sitemap: https://DOMEN/sitemap.xml
   curl -s  https://DOMEN/sitemap.xml | head -c 300         # https://DOMEN/… manzillar
   curl -s -o /dev/null -w '%{http_code}\n' https://DOMEN/yoq-sahifa   # 404
   curl -sI http://DOMEN/ | head -3                          # 301/308 → https (proksi)
   ```

## 1. Domen qo‘shish va tasdiqlash

1. <https://search.google.com/search-console> → **Add property** → **Domain** (`domen.uz`, barcha subdomen va http/https birga).
2. Google bergan `google-site-verification=…` **TXT** yozuvini domen DNS'iga qo‘shing (registrator paneli).
3. 5–60 daqiqadan keyin **Verify**. (Muqobil: URL-prefix property + HTML meta teg — bu holda tegni `frontend/index.html` `<head>` ga qo‘shib, `python3 boshqaruv.py build` qiling.)

## 2. Sitemap yuborish

**Indexing → Sitemaps** → `sitemap.xml` → **Submit**. Kutiladigan: ~717 URL "Discovered" (1–2 hujjatli bo‘limlar ataylab chiqarilgan — FINAL_SEO_AUDIT.md).
Sitemap avtomatik yangilanadi (admin yangi shablon qo‘shsa — 10 soniya ichida).

## 3. Indekslashni kuzatish

- **Indexing → Pages**: "Indexed" va "Not indexed" sabablari.
  - "Excluded by ‘noindex’ tag" — `/profile`, `/admin`, qidiruv natijalari: **kutilgan**.
  - "Not found (404)" — eski/xato havolalar: kutilgan.
  - "Duplicate, Google chose different canonical" — ko‘rib chiqing (canonical `PUBLIC_URL` ga mosmi).
- **URL Inspection**: masalan `https://DOMEN/studio/2703` → **Test live URL** → "Page is available to Google",
  **View tested page → Screenshot/HTML** (prerender mazmuni ko‘rinadi) → **Request indexing** (asosiy 10–20 sahifa uchun).

## 4. Strukturali ma'lumot va mobil

- **Enhancements → Breadcrumbs**: xatolar 0 bo‘lishi kerak.
- Qo‘shimcha: <https://search.google.com/test/rich-results> va <https://validator.schema.org> ga bosh sahifa va bitta studiya URL.
- Mobil qulaylik: Lighthouse (Chrome DevTools) yoki PageSpeed Insights <https://pagespeed.web.dev>.

## 5. Natijalarni kuzatish

- **Performance → Search results**: so‘rovlar, ko‘rsatishlar, CTR, o‘rtacha pozitsiya. 2–4 haftadan keyin haqiqiy so‘rovlar
  bo‘yicha sarlavha/tavsiflarni moslang (`SEO_STRATEGY.md` 7-bo‘lim).
- **Experience → Core Web Vitals**: field ma'lumot (yetarli trafik bo‘lgach).
- **Security & Manual actions**: muntazam tekshiring.

## 6. Yandex Webmaster (O‘zbekiston uchun tavsiya)

<https://webmaster.yandex.com> → sayt qo‘shish → meta teg yoki DNS bilan tasdiqlash → **Indexing → Sitemap files** →
`https://DOMEN/sitemap.xml`; **Regionality**: O‘zbekiston.

## 7. Muammolarni aniqlash

| Belgi | Tekshirish |
|---|---|
| Sahifa indekslanmayapti | URL Inspection → "Indexing allowed?" (`X-Robots-Tag`), canonical, status 200 |
| Soft 404 | `curl -o /dev/null -w '%{http_code}'` — mavjud bo‘lmagan URL 404 qaytarishi kerak |
| Shaxsiy sahifa natijalarda | bo‘lmasligi kerak: `noindex` + avtorizatsiya; topilsa — **Removals** va sarlavhani tekshiring |
| Eski http manzillar | proksi 301 → https; canonical https |
