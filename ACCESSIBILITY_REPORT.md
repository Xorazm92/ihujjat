# iHujjat — Accessibility (WCAG 2.2 AA) hisoboti

> 2026-11-26. Avtomatik tekshiruvlar haqiqatda ishga tushirilgan. Avtomatik vositalar WCAG mezonlarining taxminan
> 30–40% ini qamraydi; to‘liq muvofiqlik uchun ekran o‘quvchi (NVDA/VoiceOver) bilan qo‘lda sinov tavsiya etiladi.

## Usul

- **axe-core 4.10.2**, teglar: `wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`; har sahifa **yorug‘ va qorong‘i** mavzuda,
  `prefers-reduced-motion: reduce`; 1280 px va 375 px kenglikda.
- Sahifalar: `/`, `/catalog`, `/catalog?node=contracts`, `/studio/2703`, `/studio/sp_r`, `/archive`, `/companies`, `/wallet`,
  `/profile`, `/special`, `/admin` va 7 ta admin bo‘limi, `/media/course`, 404 — mehmon va kirgan (owner) holatda.
- **Lighthouse** accessibility auditlari; **klaviatura**: haqiqiy Tab hodisalari bilan fokus tartibi va fokus ko‘rinishi;
  **sensor nishon** o‘lchami (≥ 24×24 px, WCAG 2.5.8); 10 ta ekran kengligida gorizontal toshib ketish.

## Natija

| Tekshiruv | Natija |
|---|---|
| axe — kirgan foydalanuvchi, 20 sahifa × 2 mavzu | **0 buzilish** (40/40) |
| axe — mehmon, 4 sahifa × 2 mavzu | **0 buzilish** (8/8) |
| axe — mobil 375 px, 4 sahifa × 2 mavzu | **0 buzilish** (8/8) |
| Lighthouse Accessibility (studiya) | 94 → **100**; katalog `heading-order`, `select-name` — o‘tdi |
| Klaviatura: fokus tartibi (bosh, studiya) | mantiqiy; har to‘xtashda ko‘rinadigan fokus |
| Gorizontal toshish (320–1920 px, 13 sahifa) | **yo‘q** |

## Topilgan va tuzatilgan muammolar

| WCAG | Muammo | Tuzatish |
|---|---|---|
| 1.4.3 Kontrast | Brend to‘q sariq, ikkinchi darajali matn, tanga, ogohlantirish, Telegram tugmasi (3.0–3.7:1) | Tokenlar eng yaqin AA soyasiga (oldingi bosqich): barcha juftliklar 4.56–9.8:1 |
| 1.4.3 | Footer pastki qatori (oq 50%, 4.48:1) | oq 75% |
| 1.4.3 | Qorong‘i mavzuda tanga/xavf/media tugmalari va logotip "iH" ustida oq matn (1.8–2.6:1) | qorong‘i mavzuda to‘q matn (7.2–9.8:1) |
| 2.1.1 / 4.1.2 | Hujjat ko‘rinishi aylantiriladigan hududi klaviaturadan ochilmasdi | `tabIndex=0`, `role="region"`, `aria-label` |
| 4.1.2 Nom | Mobil "Kirish" tugmasi matni yashirin, nomi yo‘q (Lighthouse topdi) | `aria-label="Telegram orqali kirish"` |
| 4.1.2 | Katalog saralash `<select>` nomsiz | `aria-label="Saralash"` |
| 1.3.1 Sarlavhalar | Katalogda H1 → H3 (H2 yo‘q); 404/kirish/ruxsat ekranlarida H1 yo‘q; katalog H1 sahifa sarlavhasiga mos emas | yashirin H2, `EmptyState level="h1"`, H1 = "Yuridik hujjatlar katalogi" |
| 2.5.8 Nishon o‘lchami | Breadcrumb, "+ Yangi", footer huquqiy havolalari 16 px | `min-h-6` (24 px) |
| 2.4.7 Fokus | Qidiruv maydoni fokusi xira (15% halqa) | 35% halqa + brend chegarasi |
| 2.4.3 / 2.1.2 | Modal oynalarda fokus tuzog‘i yo‘q edi; sarlavha bog‘lanmagan | fokus tuzog‘i, `aria-labelledby` (oldingi bosqich) |
| 4.1.3 Holat | Bildirishnomalar e'lon qilinmasdi | `aria-live="polite"`, xato — `role="alert"` |
| 2.4.1 | O‘tkazib yuborish havolasi yo‘q edi | "Asosiy mazmunga o‘tish" |
| 2.3.3 | — | `prefers-reduced-motion` hurmat qilinadi |

## Qo‘lda tekshirish tavsiyasi (ochiq)

1. NVDA (Windows) / VoiceOver (iOS) bilan: kirish → hujjat to‘ldirish → Word yaratish oqimi.
2. 200% / 400% kattalashtirish (1.4.4 / 1.4.10) — kengliklar bo‘yicha toshish testi o‘tgan, lekin vizual ko‘rib chiqish kerak.
3. Hujjat jonli ko‘rinishi (A4) — kirill matn, ekran o‘quvchida o‘qilishi.
