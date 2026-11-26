# iHujjat — Yakuniy accessibility hisoboti (WCAG 2.2 AA)

> 2026-11-26. Avtomatik va dasturiy tekshiruvlar haqiqatda bajarilgan. **Haqiqiy ekran o‘quvchi (NVDA / VoiceOver / TalkBack)
> bilan sinov BAJARILMAGAN** — bu muhitda (Linux, headless) mavjud emas. Qo‘lda bajarish bo‘yicha aniq qadamlar 5-bo‘limda.
> ACCESSIBILITY_REPORT.md (oldingi bosqich) saqlangan.

## 1. Natija

| Tekshiruv | Natija |
|---|---|
| axe-core 4.10.2 — teglar `wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa` **+ best-practice** | yakuniy: **0 buzilish** (86 + 20 qayta tekshiruv; owner/foydalanuvchi/mehmon; yorug‘/qorong‘i; 1280 va 375 px) |
| Accessibility tree (CDP `getFullAXTree`) — 6 sahifa | nomsiz boshqaruv elementi **0**; landmark'lar: banner, navigation, main, contentinfo, search |
| Forma xatolari | xato matni `aria-describedby` orqali bog‘langan, `aria-invalid`, majburiy maydon "(majburiy)" deb o‘qiladi |
| Klaviatura | fokus tartibi mantiqiy, har to‘xtashda ko‘rinadigan fokus; modal fokus tuzog‘i; Escape yopadi; Ctrl+K |
| Sensor nishonlari | ≥ 24×24 px (WCAG 2.5.8) |
| Reduced motion | `prefers-reduced-motion` — animatsiyalar o‘chadi |
| Lighthouse Accessibility | studiya va profil **100** |

## 2. Shu bosqichda topilgan va tuzatilgan

Kengaytirilgan qamrov (best-practice qoidalari, barcha FinCo sahifalari, oddiy foydalanuvchi roli, kutilayotgan so‘rovli ma'lumot)
oldingi "0 buzilish" natijasida ko‘rinmagan muammolarni topdi:

| WCAG | Muammo | Tuzatish |
|---|---|---|
| 1.3.1 / 2.4.6 | Bo‘sh holatlar H1 dan keyin H3 (heading-order) — arxiv, firmalar, shablonlar | `EmptyState` standart darajasi H2 |
| 1.3.1 | Studiyada ikkita H1 (ko‘rinishdagi hujjat sarlavhasi) | ko‘rinishda H2 |
| 1.3.1 / 2.4.6 | Oddiy foydalanuvchi `/admin` — H1 yo‘q | `level="h1"` |
| 1.3.1 / 4.1.2 | Soliq sahifasidagi diapazon slayderlari nomsiz | `aria-label` + `aria-valuetext` |
| 4.1.2 | Progress barlar nomsiz (2 sahifa) | `label` endi **majburiy prop** (TypeScript kafolati) |
| 1.3.1 / 3.3.1 | `Field` label faqat `htmlFor` berilganda bog‘lanardi; xato matni maydonga bog‘lanmagan | avtomatik `id`, `aria-describedby`, `aria-invalid` — barcha formalar uchun markaziy |
| 1.4.3 / 1.4.11 | Qorong‘i mavzuda boshqaruv tab hisoblagichi va qidiruv tugmasi ikonkasi (2.57:1) | `on-brand` tokeni (7.37:1) |

## 3. Ranglar (kontrast)

Yorug‘: brend `#c24722` — oq matn 4.98:1, sahifada 4.56–4.98:1; ikkinchi darajali matn 4.6+; qorong‘i mavzuda brend ustida to‘q matn 7.37:1.
Barcha juftliklar oldingi bosqichda hisoblangan va axe bilan ikki mavzuda tasdiqlangan.

## 4. Studiya (murakkab forma) — alohida

- Har maydon: label, tur bo‘yicha `inputMode`, xato matni bog‘langan.
- Jonli ko‘rinish: `role="region"`, nomlangan, klaviaturadan fokuslanadi va aylantiriladi; ko‘rinishdagi maydonni bosish formadagi
  maydonga fokus beradi.
- Natija oynasi (Hujjat tayyor) — `role="dialog"`, `aria-labelledby`, fokus tuzog‘i.
- Bildirishnomalar `aria-live="polite"`, xatolar `role="alert"`.

## 5. Qo‘lda ekran o‘quvchi sinovi (BAJARILISHI KERAK)

**NVDA + Firefox/Chrome (Windows):**
1. Bosh sahifa: `H` bilan sarlavhalar bo‘ylab — H1 "Har qanday yuridik hujjat — 3 daqiqada", keyin H2 bo‘limlar. `D` — landmark'lar (banner, navigation, main, contentinfo).
2. "Asosiy mazmunga o‘tish" havolasi birinchi `Tab` da o‘qiladi va asosiy mazmunga o‘tkazadi.
3. `/studio/2703`: `Tab` bilan maydonlar — har birida nom va (xato bo‘lsa) xato matni o‘qilishi; bo‘sh holda "Word yaratish" → xato e'loni (`alert`).
4. "Tez to‘ldirish" → "Matndan" → matn joylash → "Rekvizitlarni qo‘yish" → "N ta maydon to‘ldirildi" e'lon qilinishi.
5. Kirish oynasi: ochilganda fokus oyna ichida, `Escape` yopadi, fokus tugmaga qaytadi.
6. Firmalar → "Firma qo‘shish" → bo‘sh saqlash → har maydon "Majburiy maydon" bilan o‘qilishi.

**VoiceOver (macOS Safari / iOS Safari):** rotor (VO+U) bilan sarlavhalar va landmark'lar; iOS'da pastki menyu tugmalari nomi; drawer ochilganda fokus.
**TalkBack (Android Chrome):** pastki menyu, drawer, studiya "Maydonlar / Ko‘rinish" almashtirgichi, modal (pastdan chiqadigan oyna) — swipe bilan barcha boshqaruvlar nomi.

Har sinov natijasini (o‘tdi/o‘tmadi, ekran o‘quvchi va brauzer versiyasi) shu bo‘limga yozing.
