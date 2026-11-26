# iHujjat — Performance hisoboti

> 2026-11-26. Barcha raqamlar shu kompyuterda haqiqatda o‘lchangan; to‘qilgan ball yo‘q.
> Bu **lab** o‘lchovlari (sintetik). Haqiqiy foydalanuvchi (field) Core Web Vitals — sayt ommaga chiqib,
> Search Console "Core Web Vitals" hisobotida ma'lumot to‘plangandan keyin ma'lum bo‘ladi.

## Usul

1. **CDP harness** (Chrome DevTools Protocol, headless Chrome): mobil 390×844 @3x, **4× CPU sekinlashtirish**,
   tarmoq 1.6 Mbit/s, 150 ms RTT, kesh o‘chiq. `PerformanceObserver` bilan LCP, CLS (manbalari bilan), FCP; uzatilgan baytlar.
   INP: studiya maydoniga 26 ta haqiqiy klaviatura hodisasi, Event Timing (≥16 ms) eng uzun davomiyligi.
2. **Lighthouse 12.2.1** (mobil, simulyatsiyalangan throttling).

## Oldin → keyin (CDP, mobil, 4× CPU)

| Sahifa | LCP | CLS | FCP | Script (uzatilgan) |
|---|---|---|---|---|
| `/` | 4.25 s → **0.64 s** | 0.021 → **0.001** | 3.55 s → **0.64 s** | 477 → **150 KB** |
| `/catalog` | 3.40 s → **0.69 s** | **0.301** → **0.001** | 3.40 s → **0.69 s** | 485 → **153 KB** |
| `/studio/2703` | 4.34 s → **0.66 s** | 0.123 → **0.015** | 3.40 s → **0.66 s** | 507 → **162 KB** |

CSS: 73 → **15 KB**. Maqsadlar: LCP ≤ 2.5 s ✅, CLS ≤ 0.1 ✅.
**INP:** studiyada eng uzun interaksiya **40 ms**, katalogda **24 ms** (4× CPU) — maqsad ≤ 200 ms ✅.

## Lighthouse (mobil, simulyatsiya)

| Sahifa | Performance | Best Practices | SEO | Accessibility | LCP (Lantern) | TBT |
|---|---|---|---|---|---|---|
| `/` | 89 | 100 | 100 | n/a¹ | 2.8 s | 220 ms |
| `/catalog` | 85 | 100 | 100 | n/a¹ | 2.9 s | 320 ms |
| `/catalog?node=contracts` | 84 | 100 | 100 | n/a¹ | 2.9 s | 340 ms |
| `/studio/2703` | 85 | 100 | 100 | **100** | 3.3 s | 230 ms |

Oldin (studiya): Performance 89, Accessibility 94, Best Practices 96 (mehmon uchun `/api/wallet` 401 konsol xatosi — tuzatildi).

¹ Lighthouse'ning trace'ga bog‘liq auditlari (`largest-contentful-paint-element`, `layout-shifts`, `color-contrast`) server
prerender elementi React tomonidan almashtirilganda "error" beradi — bu o‘lchov artefakti. Shu sahifalar axe-core bilan
alohida tekshirildi: **0 ta buzilish** (ACCESSIBILITY_REPORT.md).

**Ikki o‘lchov nega farq qiladi:** Lantern LCP'ni React ilova chizgan yakuniy element bo‘yicha modellashtiradi; CDP esa
brauzerning haqiqiy LCP hodisasini o‘lchaydi — server prerender mazmuni (haqiqiy matn) 0.6–0.7 s da chiziladi. Ikkalasi ham
halol natija; ilova qismining yuklanishini yanada tezlashtirish uchun quyidagi "qolgan imkoniyatlar"ga qarang.

## Amalga oshirilgan optimizatsiyalar

| O‘zgarish | Ta'siri |
|---|---|
| Serverda **gzip** (matnli fayllar; o‘zgarmas assetlar bir marta siqilib xotirada saqlanadi) | JS 439 → 139 KB, CSS 74 → 14 KB |
| **Server prerender** (har URL uchun H1, matn, havolalar) | FCP/LCP JS kutmaydi |
| Bosh sahifa H1 va paragraf **animatsiyasiz**; sahifa o‘tish animatsiyasi birinchi ochilishda o‘chiq | LCP elementi opacity:0 dan boshlanmaydi |
| `<main>` minimal balandligi (footer pastda) | Katalog CLS 0.30 → 0.001, studiya 0.12 → 0.015 |
| Bosh sahifadan boshqa barcha sahifalar **lazy** (oldingi bosqich) + buyruqlar oynasi (Ctrl+K) lazy | dastlabki JS kamaydi |
| Mehmonda keraksiz `/api/wallet` so‘rovi yo‘q | 1 so‘rov va konsol xatosi kamaydi |
| `/assets/*` — 1 yillik immutable kesh; HTML — `no-cache` | takroriy tashriflarda faqat HTML yuklanadi |
| Shriftlar: fontsource variable, `unicode-range` + `font-display: swap` | faqat kerakli subsetlar (lotin) yuklanadi |

## Qolgan imkoniyatlar (amalga oshirilmagan — sababi bilan)

- **Ishlatilmagan JS ~67 KB** (asosan `motion` animatsiya kutubxonasi). `LazyMotion` + `m` komponentlariga o‘tish ~25–30 KB gzip
  tejaydi, lekin ~20 faylni o‘zgartiradi — keyingi bosqich uchun tavsiya. TBT 220–340 ms ham asosan shundan.
- **Brotli**: Python server faqat gzip; production'da Caddy/nginx `encode zstd gzip` (deploy/Caddyfile da yoqilgan) qo‘shimcha siqadi.
- Rasmlar: saytda rastr rasm deyarli yo‘q (ikonkalar SVG); OG rasm 50 KB PNG.

## Qayta o‘lchash

```bash
# CDP harness va Lighthouse — scratch papkada (loyiha bog‘liqliklariga qo‘shilmagan):
npx -y lighthouse@12.2.1 https://SAYT/ --only-categories=performance,accessibility,best-practices,seo --view
```
Field ma'lumot: Search Console → Core Web Vitals (28 kunlik CrUX ma'lumoti to‘plangach).
