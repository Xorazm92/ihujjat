# iHujjat — Frontend audit

> 2026-11-26. Batafsil o‘lchovlar: PERFORMANCE_REPORT.md, ACCESSIBILITY_REPORT.md, SEO_STRATEGY.md.

## 1. Arxitektura (ko‘rib chiqildi)

React 19 + TypeScript strict + Vite 5 + Tailwind v4, **Feature-Sliced Design** (`app / pages / widgets / features / entities / shared`).
O‘z router (History API) va query kesh. 20 ta marshrut: 3 ta ommaviy (bosh, katalog, studiya), 7 ta kabinet/boshqaruv, 6 ta ichki FinCo media, 404.
Freymvork almashtirish **asoslanmagan** deb topildi: SEO muammosi server prerender va har URL uchun `<head>` bilan hal qilindi,
mavjud funksionallik va Telegram integratsiyasi o‘zgarmadi.

## 2. Topilgan muammolar (ustuvorlik bo‘yicha) va holati

| # | Muammo | Ustuvorlik | Holat |
|---|---|---|---|
| 1 | Barcha URL bir xil `<title>`/description, canonical yo‘q, robots.txt/sitemap yo‘q, mavjud bo‘lmagan sahifalar **200** (soft-404) | Kritik (SEO) | ✅ server SEO renderer + 404 |
| 2 | JavaScript **siqilmagan** holda yuborilardi (477 KB) | Kritik (perf) | ✅ gzip → 150 KB |
| 3 | Mobil LCP 3.4–4.3 s; katalog CLS 0.30, studiya 0.12 | Yuqori | ✅ LCP 0.64–0.69 s, CLS ≤ 0.015 |
| 4 | Kontentni JS'siz ko‘rib bo‘lmasdi (Yandex/ijtimoiy botlar uchun bo‘sh sahifa) | Yuqori | ✅ prerender |
| 5 | Shaxsiy sahifalar va API uchun indekslash qoidasi yo‘q | Yuqori (maxfiylik) | ✅ `noindex` (meta + header), API `X-Robots-Tag` |
| 6 | Mobil "Kirish" tugmasi nomsiz; saralash `select` nomsiz; sarlavhalar ierarxiyasi buzilgan; 16 px nishonlar | Yuqori (a11y) | ✅ |
| 7 | Qorong‘i mavzuda bir nechta tugma/logotip kontrasti 1.8–2.6:1 | Yuqori (a11y) | ✅ 7.2–9.8:1 |
| 8 | Favicon (ko‘k "i") sayt brendiga (to‘q sariq "iH") mos emas; OG rasm, manifest yo‘q | O‘rta (brend) | ✅ SVG favicon, 192/512, apple-touch, manifest, 1200×630 OG |
| 9 | Hero H1 va sahifa o‘tishi `opacity:0` dan animatsiya — LCP kechikishi | O‘rta | ✅ birinchi chizishda animatsiya yo‘q |
| 10 | Mehmon studiyada `/api/wallet` 401 (konsol xatosi) | O‘rta | ✅ so‘rov faqat oyna ochilganda |
| 11 | Bosh sahifada ichki FinCo media banneri barcha uchun; mobil pastki menyuda "Media" | O‘rta (IA) | ✅ banner faqat egaga; menyuda "Firmalar" |
| 12 | Bosh sahifada "Qanday ishlaydi"dan keyin imkoniyatlar, Telegram, narx, xavfsizlik, FAQ, yakuniy CTA yo‘q | O‘rta (konversiya) | ✅ qo‘shildi (faqat haqiqiy faktlar) |
| 13 | Katalog H1 ("Barcha shablonlar") sahifa sarlavhasiga mos emas | Past | ✅ "Yuridik hujjatlar katalogi" |
| 14 | Media sahifalarida to‘g‘ri bo‘lmagan apostrof (`o'` o‘rniga `o‘`) — 39 joy | Past (matn) | ✅ |
| 15 | Ctrl+K oynasi dastlabki bundle'da | Past | ✅ lazy |

## 3. Dizayn tizimi

Tokenlar `frontend/src/app/styles.css` (`@theme inline` + CSS o‘zgaruvchilar), yorug‘/qorong‘i:

| Guruh | Qiymatlar |
|---|---|
| Ranglar | `canvas, cream, surface, sunken, line, line-strong, ink, muted, faint`; `brand #c24722` (AA), `deep #0f5c5a`, `coin`, `ok`, `warn`, `danger`, `media` + `-soft` fonlari; bo‘limlar `--sec-*` |
| Tipografiya | Fraunces Variable (`.display` sarlavhalar), Inter Variable (matn), mono; o‘lchamlar 11–60 px, sarlavhalar 600, matn 400–500 |
| Radius | `rounded-full` (tugma/chip), `rounded-2xl` (maydon), `rounded-3xl` (karta/modal) |
| Soyalar | `shadow-card`, `shadow-lift`, `shadow-pop` |
| Komponentlar | `Button` (primary/secondary/ghost/danger/media/coin × sm/md/lg, loading), `IconButton`, `Input/Textarea/Select` (invalid holati), `Field`, `Switch`, `Segmented`, `Badge`, `ProgressBar`, `Skeleton`, `EmptyState` (sarlavha darajasi), `ErrorState`, `PageHeader`, `Stat`, `Modal` (fokus tuzog‘i), toast + confirm |
| Holatlar | hover / `:focus-visible` (2 px brend chegarasi) / active / disabled (50%) / loading (spinner) |
| Breakpointlar | Tailwind `sm 640`, `md 768`, `lg 1024`, `xl 1280`; `--header-h` 77/121 px |

Dizayn identiteti saqlandi (marketplace uslubi, brend ranglari, Fraunces sarlavhalar); faqat kontrast, ierarxiya va izchillik tuzatildi —
"tasodifiy qayta dizayn" qilinmadi.

## 4. Responsivlik

Avtomatik test: 13 sahifa × 10 kenglik (320, 360, 375, 390, 414, 768, 1024, 1280, 1440, 1920) — **gorizontal toshish yo‘q**.
Mobil: drawer menyu, pastki tezkor menyu, modal pastdan chiqadi, studiya "Maydonlar / Ko‘rinish" almashtirgichi, jadvallar kartaga aylanadi.

## 5. Xavfsizlik (o‘zgarmadi / kuchaytirildi)

Autentifikatsiya, sessiya (HttpOnly), CSRF (Origin), avtorizatsiya, rate limit, xavfsizlik sarlavhalari saqlandi.
SEO uchun hech qanday nazorat bo‘shatilmadi; public HTML, metadata, JSON-LD va sitemap'da foydalanuvchi ma'lumoti yo‘q (test bilan).
Frontend bundle'da sir yo‘q.

## 6. Qolgan imkoniyatlar

- `motion` → `LazyMotion` (≈25–30 KB gzip, TBT kamayadi).
- ESLint konfiguratsiyasi yo‘q — sifat nazorati TypeScript `strict` orqali; ESLint qo‘shish keyingi bosqich (yangi bog‘liqlik talab qiladi).
- Ekran o‘quvchi bilan qo‘lda sinov (ACCESSIBILITY_REPORT.md).
