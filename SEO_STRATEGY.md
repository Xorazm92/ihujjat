# iHujjat — SEO strategiyasi

> 2026-11-26. Texnik qismlar amalga oshirilgan va avtomatik testlar bilan tekshirilgan (`tests/test_seo.py`).
> Qidiruv hajmi (search volume) ma'lumotlari **o‘lchanmagan** — quyidagi kalit so‘zlar mahsulot funksiyasi va
> qidiruv niyatiga asoslangan; ishga tushgach Google Search Console va Yandex Wordstat bilan tasdiqlanadi.
> Hech qanday reyting yoki indekslanish va'da qilinmaydi.

## 1. Mahsulot va auditoriya

iHujjat — O‘zbekiston qonunchiligi asosidagi **670 ta rasmiy (yurxizmat.uz) yuridik hujjat shabloni**ni onlayn
to‘ldirib, Word (.docx) olish xizmati. Auditoriya: tadbirkorlar (MChJ, YaTT), buxgalterlar, kadrlar bo‘limi xodimlari,
jismoniy shaxslar. Asosiy til — o‘zbek (lotin interfeys; hujjat matni rasmiy shablondagi kabi kirill).

**Atayin nishonga olinmagan so‘zlar.** Topshiriqda keltirilgan "elektron hujjat aylanishi" (EDO, masalan, Didox/Faktura.uz turidagi
xizmatlar) iHujjat funksiyasiga **mos emas**: iHujjat hujjat aylanishi, imzolash yoki yuborish tizimi emas.
Bu so‘zlarni nishonga olish foydalanuvchini aldaydi va bounce oshiradi — shuning uchun ishlatilmadi.

## 2. Kalit so‘zlar → sahifalar xaritasi (kannibalizatsiyasiz)

| Qidiruv niyati | Asosiy so‘zlar (lotin / kirill) | Sahifa | Izoh |
|---|---|---|---|
| Brend + umumiy | iHujjat; yuridik hujjat shablonlari; hujjat namunalari onlayn; shartnoma namunasi word | `/` | Bosh sahifa — yagona umumiy nishon |
| Katalog | hujjat shablonlari; yuridik hujjatlar namunalari | `/catalog` | Barcha bo‘limlar |
| Bo‘lim | shartnoma namunalari; ariza namunasi; buyruq namunasi; notarial ishonchnoma namunasi; da’vo arizasi namunasi; ta’sischilar qarori namunasi | `/catalog?node=<bo‘lim>` (6 asosiy + ichki bo‘limlar) | Har bo‘lim o‘z nomi bilan |
| Aniq hujjat (long-tail) | "ijara shartnomasi namunasi", "oldi-sotdi shartnomasi word", "ишончнома намунаси", "ishga qabul qilish buyrug‘i namunasi" … | `/studio/<id>` (668 ta) | Har shablon — o‘z sahifasi; asl kirill nomi ham sahifada (`lang="uz-Cyrl"`) |

Kannibalizatsiyaga qarshi: bosh sahifa aniq hujjat nomlari uchun raqobatlashmaydi (faqat havola beradi);
qidiruv natijalari (`?q=`), saralash va 2+ sahifalar `noindex, follow` — bitta niyat uchun bitta kanonik URL.

## 3. Texnik SEO (amalga oshirilgan)

SPA (React) bo‘lgani uchun freymvork almashtirilmadi; o‘rniga **server tomonida har URL uchun to‘liq `<head>` va prerender**
(`ihujjat/interfaces/http/seo.py`). Bu JavaScript bajarmaydigan botlar (Yandex qisman, ijtimoiy tarmoq ko‘rinishlari) uchun
ham to‘liq mazmun beradi; React yuklanganda shu ma'lumotni o‘zi chizadi (cloaking emas — bir xil mazmun).

| Talab | Holat |
|---|---|
| Noyob `<title>` (≤ ~65 belgi) | ✅ har ommaviy sahifada (test: 4 sahifa → 4 noyob) |
| Noyob meta description (≤ 158 belgi) | ✅ |
| Canonical | ✅ `PUBLIC_URL` (https) asosida; shaxsiy/404 sahifalarda yo‘q |
| `robots` meta + `X-Robots-Tag` | ✅ ommaviy: `index, follow, max-image-preview:large, max-snippet:-1`; shaxsiy: `noindex, nofollow`; qidiruv: `noindex, follow`; API: `noindex, nofollow` |
| HTTP status | ✅ mavjud bo‘lmagan sahifa / hujjat / bo‘lim → **404** (soft-404 emas) |
| robots.txt | ✅ `/robots.txt` — faqat `/api/` bloklangan, Sitemap ko‘rsatilgan |
| XML sitemap | ✅ `/sitemap.xml` — 738 URL (bosh, katalog, barcha bo‘limlar, tayyor shablonlar); shaxsiy URL — 0 |
| Open Graph / Twitter | ✅ 1200×630 `og-image.png`, `og:locale=uz_UZ` |
| Favicon / manifest | ✅ SVG favicon (brend bilan bir xil), 192/512 PNG, apple-touch-icon, `site.webmanifest`, `theme-color` |
| `html lang` | ✅ `uz`; kirill nomlar `lang="uz-Cyrl"` |
| hreflang | ➖ ataylab yo‘q — sayt faqat bitta tilda (yo‘q tillar uchun hreflang qo‘yilmaydi) |
| Breadcrumbs | ✅ sahifada (studiya) + `BreadcrumbList` JSON-LD |
| Ichki havolalar | ✅ bosh → bo‘limlar → hujjatlar; har hujjatda "shu bo‘limdagi boshqa hujjatlar" (12 ta) |
| SPA o‘tishlari | ✅ `useSeo` sarlavha/tavsif/canonical/robots ni yangilaydi; eski JSON-LD olib tashlanadi |
| HTTPS kanonikligi | ✅ canonical va sitemap har doim `PUBLIC_URL` (https) bilan; HTTPS'da HSTS; HTTP→HTTPS yo‘naltirish proksi (Caddy/nginx) da |

## 4. Shaxsiy ma'lumot va indekslash

- Indekslanmaydi: `/profile`, `/admin`, `/archive`, `/companies`, `/wallet`, `/special`, `/studio/sp_*`, `/media/*`, `/api/*`, qidiruv natijalari.
- **robots.txt himoya emas**: bu sahifalar backend avtorizatsiyasi bilan himoyalangan (mehmon → 401; boshqa foydalanuvchi hujjati → 404).
  Shaxsiy sahifalar robots.txt da bloklanMAYDI — aks holda Google `noindex` ni ko‘ra olmaydi.
- Prerender va JSON-LD faqat ommaviy katalog ma'lumotidan quriladi; test public HTML'da sessiya/ID/email yo‘qligini tekshiradi.
- Shaxsiy hujjatlar uchun ommaviy URL umuman yo‘q (yuklash `/api/archive/{seq}/download` — sessiya + egasi tekshiruvi).

## 5. Strukturali ma'lumot (JSON-LD)

| Sahifa | Turlar | Asos |
|---|---|---|
| `/` | `Organization` (nomi, url, logo, Telegram bot `sameAs`), `WebSite` (+ `SearchAction` → `/catalog?q=`), `WebApplication` | haqiqiy ma'lumot |
| `/catalog`, bo‘limlar, studiya | `BreadcrumbList` | haqiqiy daraxt |

Ataylab qo‘shilmagan: `AggregateRating`, `Review`, narx `Offer` (soxta reyting/sharh yo‘q), `FAQPage` (2023-yildan Google
FAQ rich result'ni faqat davlat/sog‘liqni saqlash saytlariga ko‘rsatadi — FAQ sahifada ko‘rinadigan matn sifatida bor).
Test: JSON yaroqli, `BreadcrumbList` pozitsiyalari ketma-ket, to‘qilgan maydonlar yo‘q.

## 6. Bosh sahifa (konversiya + SEO)

Tuzilma: Hero (H1 + qiymat taklifi + CTA) → bo‘limlar → mashhur shablonlar → qanday ishlaydi (3 qadam) →
imkoniyatlar (6) → Telegram bilan bitta hisob → narx (haqiqiy: 5 bepul, 1 000 Ucoin, 1 Ucoin = 1 so‘m) →
xavfsizlik va maxfiylik (90 kunlik saqlash — siyosatdagi haqiqiy qoida) → FAQ (6 savol) → yakuniy CTA → footer.
Soxta sharh, mijozlar soni yoki statistika yo‘q.

## 7. Keyingi qadamlar (domen ishga tushgach)

1. `PUBLIC_URL=https://…` va Google Search Console / Yandex Webmaster — `GOOGLE_SEARCH_CONSOLE_SETUP.md`.
2. Search Console "Performance" dan haqiqiy so‘rovlar bo‘yicha sarlavhalarni moslash (taxmin emas, ma'lumot asosida).
3. Eng ko‘p ochiladigan 20–30 shablon uchun qisqa foydali izoh (qachon ishlatiladi, kerakli hujjatlar) — faqat yurist tekshirgan matn bilan.
4. Yandex uchun: Yandex Webmaster'ga sitemap; mintaqa — O‘zbekiston.
