# iHujjat — Yakuniy performance hisoboti

> 2026-11-26. Lab o‘lchovlari shu kompyuterda; field (haqiqiy foydalanuvchi) Core Web Vitals — sayt ommaga chiqib,
> Search Console'da ma'lumot yig‘ilgandan keyin. PERFORMANCE_REPORT.md (oldingi bosqich) saqlangan.

## 1. Sinov sharoitlari

| Profil | Sharoit |
|---|---|
| CDP mobil | 390×844 @3x, **4× CPU**, 1.6 Mbit/s, 150 ms RTT, kesh o‘chiq; `PerformanceObserver` (LCP, CLS, FCP) |
| CDP desktop | 1440×900, throttling yo‘q |
| Lighthouse 12.2.1 mobil | standart mobil preset (simulyatsiyalangan throttling); **5 ta ishga tushirish medianasi** |
| Lighthouse desktop | `--preset=desktop` |

**Muhim farq.** "LCP" — brauzerning haqiqiy LCP hodisasi. Mobilda bu odatda **server prerender** qilgan haqiqiy matn (JS'siz chiziladi).
Shuning uchun alohida **"React ilova ko‘rindi"** vaqti ham o‘lchandi (prerender mazmuni ilova bilan almashtirilgan payt). Ikkisi aralashtirilmaydi.

## 2. Bundle (haqiqiy o‘lchov, gzip -9)

| | Oldin | Keyin |
|---|---|---|
| Dastlabki yuklash (JS + CSS) | 162.8 KB | **146.4 KB** |
| Asosiy JS bo‘lagi | 134.8 KB | **117.8 KB** |
| Animatsiya imkoniyatlari (`domMax`) | asosiy bo‘lakda | alohida 18.1 KB, asinxron |

Animatsiya optimizatsiyasi: `motion@12` → `LazyMotion` + `m` (strict) — **−17.0 KB** dastlabki yuklashda (oldingi baho 25–30 KB edi;
o‘lchov 17 KB). `domMax` tanlandi (`domAnimation` emas), chunki `layoutId` (tab chizig‘i, mobil menyu nuqtasi) ishlatiladi.
`strict` rejim: og‘ir `motion` komponenti qolsa xato beradi; E2E 37/37 da konsol xatosi 0.

Asosiy bo‘lak tarkibi (sourcemap): React DOM ~57%, motion yadrosi ~30%, ilova kodi <10%.

## 3. CDP natijalari (yakuniy build)

**Mobil (4× CPU):**

| Sahifa | LCP | Prerender FCP | React ilova ko‘rindi | CLS |
|---|---|---|---|---|
| `/` | 808 ms | 808 ms | 1 995 ms | 0.001 |
| `/catalog` | 788 ms | 788 ms | 1 863 ms | 0.001 |
| `/catalog?node=contracts` | 792 ms | 792 ms | 1 907 ms | 0.001 |
| `/studio/2703` | 864 ms | 864 ms | 2 211 ms | 0.015 |
| `/profile` (kirish taklifi) | 692 ms | 692 ms | 1 867 ms | 0.001 |

Hatto eng qat'iy talqinda (LCP = React ilova chizilgan payt) ham barcha sahifalar **≤ 2.5 s**.

**Desktop:** LCP 380–788 ms, React ilova 162–319 ms, CLS ≤ 0.017.
**INP (oldingi bosqich o‘lchovi):** studiyada 26 belgini yozishda eng uzun interaksiya 40 ms (4× CPU) — maqsad ≤ 200 ms.

## 4. Lighthouse

**Mobil — 5 ishga tushirish medianasi:**

| Sahifa | Performance (5 run) | Median | LCP | TBT | CLS |
|---|---|---|---|---|---|
| `/` | 79, 88, 79, 82, 84 | **82** | 2.5 s | 462 ms | 0.001 |
| `/catalog` | 86, 89, 85, 84, 89 | **86** | 3.0 s | 225 ms | 0 |
| `/catalog?node=contracts` | 85, 89, 88, 86, 89 | **88** | 3.0 s | 224 ms | 0 |
| `/studio/2703` | 80, 84, 84, 85, 86 | **84** | 3.3 s | 214 ms | 0 |
| `/profile` | 93, 92, 92, 94, 91 | **92** | 2.9 s | 74 ms | 0 |

Accessibility / Best Practices / SEO (mobil va desktop): BP **100** hammasida; SEO **100** ommaviy sahifalarda (`/profile` 63 — ataylab noindex);
Accessibility **100** studiya va profil; bosh/katalog'da Lighthouse "n/a" — trace auditlari prerender almashtirilganda xato beradi
(o‘lchov artefakti; axe-core bilan 0 buzilish).

**Desktop:** Performance **100** (bosh, katalog, bo‘lim, studiya, profil), TBT 0 ms, CLS ≤ 0.018.

## 5. Shu bosqichdagi o‘zgarishlar va ta'siri

| O‘zgarish | O‘lchangan ta'sir |
|---|---|
| LazyMotion (strict, domMax asinxron) | dastlabki yuklash −17.0 KB gzip |
| Sessiya yuklanguncha header joyi band; kirish taklifi skeleti bir xil o‘lchamda | `/profile` desktop CLS **0.192 → 0.004** |
| Bosh sahifaning pastki bo‘limlari `Deferred` | uzun vazifalar bo‘lindi (bosh TBT median 520 → 462 ms) |
| 3D tilt faqat hover qurilmalarda | katalog TBT 330 → 225 ms, bo‘lim 430 → 224 ms, studiya 250 → 214 ms (median) |
| Telefonda 3D bezak sahnasi yo‘q | mazmun yuqoriroq; TBT ga sezilarli ta'sir yo‘q (shovqin chegarasida) |

## 6. Qolgan to‘siqlar (halol)

- **Mobil Performance 82–92 (maqsad 90)**: qolgan TBT asosan React DOM va motion yadrosining ishga tushishi (4× CPU da).
  Ilova kodi bo‘lakning <10% i. Keyingi katta yutuq faqat freymvork darajasida (masalan, Preact) yoki animatsiya kutubxonasidan butunlay
  voz kechish bilan — ikkalasi ham xavfli va asoslanmagan, shuning uchun qilinmadi.
- Lighthouse mobil LCP (Lantern simulyatsiyasi) 2.5–3.3 s — CDP'dagi haqiqiy LCP (0.7–0.9 s) dan farqi 1-bo‘limda tushuntirilgan.
- Field ma'lumot hali yo‘q (sayt ommaga chiqmagan).
- Brotli: Python server gzip; production'da Caddy `encode zstd gzip`.
