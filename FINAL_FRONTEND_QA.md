# iHujjat — Yakuniy frontend QA (sahifa bo‘yicha)

> 2026-11-26. Barcha natijalar haqiqiy production build (`frontend/dist`) ustida, izolyatsiya qilingan
> test serverida (bazaning nusxasi, sinov sessiyalari) olingan. Jonli ma'lumot o‘zgartirilmadi, Telegram'ga xabar yuborilmadi.
> Oldingi hujjatlar (FRONTEND_AUDIT.md va boshqalar) saqlangan; bu hujjat yakuniy holatni qayd etadi.

## 1. Usul

| Tekshiruv | Vosita | Natija |
|---|---|---|
| End-to-end ish oqimlari (haqiqiy sichqoncha/klaviatura hodisalari, CDP) | `e2e.mjs`: mehmon, oddiy foydalanuvchi, owner | **37/37** (18 + 7 + 12), konsol xatosi **0**, 5xx **0** |
| Gorizontal toshish | 21 marshrut × 11 kenglik (320–1920) | 0 (yakuniy natija — 4-bo‘lim) |
| Modal o‘lchamlari | 320×568 | kirish va huquqiy oynalar ekranga sig‘adi, ichki scroll |
| Accessibility | axe-core (WCAG 2.0–2.2 A/AA + best-practice), AX tree | FINAL_ACCESSIBILITY_REPORT.md |

## 2. Ish oqimlari (E2E)

**Mehmon (18/18):** hero CTA → katalog · sarlavhadagi qidiruv ("ijara" + Enter) · saralash · sahifalash · daraxt filtri ·
mega-menyu · studiyada maydon → jonli ko‘rinish yangilanadi · mehmon Word bosadi → kirish oynasi (Escape yopadi) ·
matndan avtoto‘ldirish (STIR qo‘yildi) · Ctrl+K buyruqlar oynasi (lazy) · mavzu almashtirish · FAQ · huquqiy matn oynasi ·
himoyalangan sahifa → kirish taklifi · 404 · mobil drawer · mobil pastki menyu · mobil studiya "Maydonlar/Ko‘rinish".

**Oddiy foydalanuvchi (7/7):** firma qo‘shish (bo‘sh saqlashda validatsiya xatolari → to‘ldirish → saqlash) · firmani o‘chirish
(tasdiqlash oynasi) · **Word yaratish → arxivda → yuklash 200 (.docx)** · profil saqlash · hamyon · maxsus bo‘lim so‘rov tugmasi ·
`/admin` → ruxsat yo‘q ekrani.

**Owner (12/12):** boshqaruv panelining 8 ta bo‘limi · foydalanuvchi qidirish · hisob to‘ldirish oynasi validatsiyasi (yubormasdan) ·
shablon yuklash oynasi · foydalanuvchi menyusi.

## 3. Sahifalar bo‘yicha holat

| Sahifa | Ko‘rib chiqildi / tuzatildi |
|---|---|
| Sarlavha (header) | Sessiya yuklanguncha o‘ng qism joyi band (CLS); qidiruv tugmasi qorong‘i mavzuda `on-brand` (ikonka kontrasti) |
| Mobil drawer | Yopilish animatsiyasi paytida overlay bosishni ushlamaydi (pastki menyu darhol ishlaydi) |
| Mobil pastki menyu | Asosiy / Katalog / Hujjatlar / Firmalar |
| Bosh sahifa | Pastdagi bo‘limlar `Deferred` (idle yoki ko‘rinishga yaqinlashganda); telefonda 3D bezak sahnasi ko‘rsatilmaydi (mazmun birinchi), planshet/desktopda bor |
| Katalog / bo‘lim | Kartalardagi 3D tilt faqat hover qurilmalarda; saralash, sahifalash, filtr — E2E |
| Studiya | Ko‘rinishdagi hujjat sarlavhasi H2 (sahifada bitta H1); avtoto‘ldirish, validatsiya, Word yaratish — E2E |
| Kirish talab qiluvchi sahifalar | Yuklanish skeleti kirish taklifi bilan bir xil o‘lchamda (desktop CLS 0.192 → 0.004) |
| Firmalar, Profil, Hamyon, Arxiv | Formalar: label ↔ input avtomatik, xato `aria-describedby` + `aria-invalid` |
| Boshqaruv (8 bo‘lim) | Shablonlar sarlavhasi 320 px da o‘raladi; tab hisoblagichi qorong‘i mavzuda kontrastli |
| FinCo media | Kurs sahifasidagi holat tanlagichi tor ekranda ichida aylanadi; diapazon slayderlari va progress barlar nomlangan |
| 404 / ruxsat yo‘q | H1 bilan, harakat tugmasi bilan |

## 4. Responsiv natija

Yakuniy sweep: 21 marshrut × 11 kenglik (320, 360, 375, 390, 414, 430, 768, 1024, 1280, 1440, 1920) = 231 kombinatsiya.
Topilib tuzatilgan: `/admin?tab=templates` va `/media/course` 320 px da toshardi. Yakuniy natija — PRODUCTION_READINESS.md 14-bo‘lim.

## 5. Ataylab o‘zgartirilmagan

- Brend identiteti (to‘q sariq, Fraunces sarlavhalar, marketplace uslubi) saqlandi.
- Foydali animatsiyalar (mega-menyu, tab chizig‘i, drawer, sahifa o‘tishi) saqlandi; faqat ko‘rinmaydigan (sensorli ekrandagi hover-tilt) va
  LCP ni kechiktiruvchilar olib tashlandi.
