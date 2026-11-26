# iHujjat — Production Readiness

> Holat: **2026-11-26, yakuniy tekshiruv**. Kod va testlar tayyor; **ommaviy production'ga chiqarish hali TAYYOR EMAS** —
> 4 ta qo‘lda bajariladigan qadam va domen/server kerak (12-bo‘lim). Barcha natijalar haqiqatda ishga tushirilgan tekshiruvlardan.

## 1. Loyiha haqida

iHujjat — O‘zbekiston uchun yuridik hujjatlar xizmati: 670 ta rasmiy (yurxizmat.uz) shablon,
firma rekvizitlarini bir bosishda qo‘yish, jonli A4 ko‘rinish va tayyor Word. Ikki interfeys —
**Telegram bot** (@ihujjatchibot) va **veb-sayt** — bitta tizim: bitta baza, bitta hisob, bitta qoidalar.
Qo‘shimcha modul: FinCo media studiyasi (video ssenariylar, soliq simulyatori).

## 2. Arxitektura

```
                ┌──────────── HTTPS proksi (Caddy / nginx) ────────────┐
Brauzer ───────►│  127.0.0.1:8888  ihujjat-web  (Python, Hexagonal)    │
                └──────────────────────┬──────────────────────────────┘
Telegram ◄──► ihujjat-bot (polling) ───┤   ┌───────────────────────────┐
                                       ├──►│ SQLite (WAL) companies.db │  ◄── yagona manba
              ihujjat-monitor ─────────┘   │ runtime/  + backups/      │
              (soatlik zaxira, nazorat,    └───────────────────────────┘
               Telegram kanaliga ogohlantirish)
```

| Qatlam | Joy | Vazifa |
|---|---|---|
| Domen | `ihujjat/domain` | modellar, xatolar, portlar (tashqi bog‘liqliksiz) |
| Use-case | `ihujjat/application` | katalog, studiya, hisob, boshqaruv, kirish |
| Adapterlar | `ihujjat/infrastructure` | SQLite repozitoriylar, **bot xizmatlari fasadi** (`platform.py`), shablon dvigatellari, Telegram gateway, yetkazish, bildirishnomalar |
| HTTP | `ihujjat/interfaces/http` | deklarativ router, REST, statik SPA, xavfsizlik |
| Ops | `ihujjat/ops` | systemd, monitor, zaxira/tiklash, preflight |
| Bot | `server-package/app` | **o‘zgartirilmagan** — biznes qoidalar manbai |
| Frontend | `frontend/src` (FSD) | React 19 + TS strict + Tailwind v4 |

**Yagona biznes mantiq.** Sayt bot qoidalarini qayta yozmaydi: billing (rezerv → settle → release),
hujjat raqamlash (HJ-YYYY-NNNNNN), firma va profil validatsiyasi, huquqlar (owner/admin/operatorlar),
maxsus bo‘lim, maxfiylik roziligi, admin shablonlari, arxiv kanali va ommaviy xabar — hammasi bot
klasslari orqali, bitta bazada bajariladi. Shuning uchun bot ↔ sayt ma'lumotlari darhol bir xil.

## 3. Amalga oshirilgan yaxshilanishlar (shu bosqich)

**Topilgan va tuzatilgan muammolar**
1. **Zaxira nusxa umuman olinmayotgan edi** — botdagi monitor (soatlik zaxira, ogohlantirish) hech qayerda ishga tushirilmagan. Endi `ihujjat-monitor` xizmati + `backup / verify-backup / restore` buyruqlari.
2. **Maxsus bo‘lim va 90 kunlik tozalash nisbiy yo‘llar tufayli noto‘g‘ri papkaga qarardi** (zaxira darhol, tozalash 90 kundan keyin buzilardi). Bot va monitor endi runtime papkasidan ishlaydi; sayt yo‘llarni o‘zi hal qiladi.
3. **Windows/qo‘lda ishga tushirishda bot kirish ilgagisiz ishlardi** (saytga Telegram orqali kirish ishlamasdi) — supervisor endi to‘g‘ri skriptni ishga tushiradi.
4. **Maxfiylik sozlamasi global muhit o‘zgaruvchisiga bog‘liq edi** — sayt endi o‘z runtime papkasidan o‘qiydi.
5. **Saytga birinchi kirgan foydalanuvchida hamyon yo‘q edi** (ommaviy xabar / to‘ldirishga tushmasdi).
6. Testlar `.env` dagi haqiqiy token bilan Telegram'ga so‘rov yuborishi mumkin edi — izolyatsiya qilindi.

**Yangi imkoniyatlar**: profil va maxfiylik sahifasi; maxsus bo‘lim; admin shablonlari katalogda;
to‘liq boshqaruv paneli (statistika, foydalanuvchilar va balans, shablon yuklash, ommaviy xabar,
maxsus kirishlar, adminlar va huquqlar, arxiv kanali, maxfiylik murojaatlari); hujjatni Telegramga
yuborish; **Telegram bildirishnomalari** (hisob to‘ldirildi; maxsus ruxsat berildi/rad/bekor) —
bot va sayt uchun bitta ilgak, takror yuborilmaydi.

**UI/UX**: WCAG 2.2 AA kontrast (brend, ikkinchi darajali matn, tanga, ogohlantirish, Telegram tugmasi
ranglari moslandi — barcha juftliklar ≥ 4.5:1), modal oynalarda fokus tuzog‘i va `aria-labelledby`,
`aria-live` bildirishnomalar, "Asosiy mazmunga o‘tish" havolasi, `prefers-reduced-motion`,
huquqqa qarab ko‘rinadigan navigatsiya, rozilik banneri, bo‘sh/yuklanish/xato holatlari.

**Unumdorlik**: bosh sahifadan boshqa barcha sahifalar lazy (dastlabki JS 153 → 137 KB gzip),
`/assets/*` bir yillik immutable kesh, shablonlar LRU keshi, katalog indeksi faqat versiya o‘zgarganda qayta quriladi.

## 4. Xavfsizlik ro‘yxati

- [x] SQL injection: barcha so‘rovlar parametrli (`?`); dinamik ustun nomlari faqat kod ichidagi oq ro‘yxatdan.
- [x] XSS: React avtomatik escape; jonli ko‘rinish HTML server tomonda `html.escape`, `script/style/iframe/object` olib tashlanadi.
- [x] CSRF: `SameSite=Lax` cookie + yozuvchi so‘rovlarda `Origin` tekshiruvi (403).
- [x] Kirish: Telegram deep-link + kod + aniq tasdiq (fishingga qarshi), nonce bir martalik, 5 daqiqa.
- [x] Sessiya: HttpOnly, `Secure` (HTTPS proksi ortida), 30 kun; bazada faqat SHA-256; chiqishda o‘chiriladi; eskirganlari tozalanadi.
- [x] Access control / IDOR: barcha shaxsiy ma'lumot `owner` bo‘yicha filtrlanadi (testlar bilan); admin amallari har chaqiruvda bot qoidalari bilan qayta tekshiriladi.
- [x] Rate limit (IP): kirish 8/daq, Word yaratish 30/daq, ko‘rinish 240/daq, avtoto‘ldirish 60/daq, Telegramga yuborish 12/daq, yozuvlar 120/daq; `429 + Retry-After`.
- [x] Fayl yuklash: faqat DOCX, ≤ 5 MB, ZIP-bomb/yo‘l traversal/makros tekshiruvi (bot `custom_templates.read_package`), XML `resolve_entities=False`.
- [x] Sirlar: token faqat `.env`/muhitda; frontend bundle'da yo‘q; Telegram xatolari URL'siz (token logga tushmaydi); `events.jsonl` sirsiz.
- [x] Sarlavhalar: `nosniff`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `COOP`, HTTPS'da `HSTS`.
- [x] Xatolar: 500 da ichki tafsilot ko‘rsatilmaydi (jurnalga yoziladi).
- [x] CORS: o‘chirilgan (bir manbali sayt) — boshqa domendan API chaqirib bo‘lmaydi.
- [x] Maxfiylik: versiyalangan rozilik; qaytarilsa yangi ishlov to‘xtaydi; 90 kunlik tozalash (bot).
- [x] Parol saqlanmaydi (parolsiz kirish).
- [ ] **Siz bajarasiz:** `chmod 600 .env` (hozir boshqa foydalanuvchilar o‘qiy oladi).
- [ ] Webhook ishlatilmaydi (polling) — tekshiruv talab qilinmaydi.

## 5. Testlar (haqiqatda ishga tushirilgan)

| To‘plam | Buyruq | Natija |
|---|---|---|
| Backend (unit + API + integratsiya, vaqtinchalik bazada) | `python3 -m unittest discover -s tests` | **37/37 OK** |
| Frontend unit | `cd frontend && npm test` | **8/8 pass** |
| TypeScript strict | `npm run typecheck` | **0 xato** |
| Production build | `npm run build` | **muvaffaqiyatli** |
| Docker | `docker build -t ihujjat .` + konteyner smoke-test | **build OK**, health/katalog/SPA/preview 200, root bo‘lmagan foydalanuvchi |
| Live smoke | `/api/health` | `db: ok, bot: ok, backup: 0.1 soat` |

Qamrov: kirish oqimi (bot ilgagi bilan), foydalanuvchilar izolyatsiyasi, mehmon cheklovlari, CSRF,
rate limit, HSTS, profil, maxfiylik (qaytarish yozuvlarni bloklaydi), maxsus bo‘lim (so‘rov → tasdiq →
bepul Word → bekor qilish), admin shablon (tahlil → e'lon → katalog → Word), admin huquqlari va
operator ruxsatlari, balans to‘ldirish idempotentligi, ommaviy xabar navbati, bildirishnomalar
(bir marta), zaxira → tekshirish → tiklash, buzilgan zaxira rad etiladi, preflight, monitor moslagichi.

## 6. Muhit o‘zgaruvchilari

| O‘zgaruvchi | Majburiy | Production qiymati | Izoh |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | ha | @BotFather | kirish, bot, yetkazish, ogohlantirish |
| `BOT_USERNAME` | yo‘q | `ihujjatchibot` | bo‘sh — avtomatik |
| `WEB_HOST` / `WEB_PORT` | yo‘q | `127.0.0.1` / `8888` | proksi ortida |
| `PUBLIC_URL` | tavsiya | `https://hujjat.example.uz` | monitor tashqi tekshiruvi |
| `WEB_AUTH` | yo‘q | `telegram` | `local` faqat test |
| `WEB_DEMO_TOPUP` | yo‘q | `0` | `1` — egasiga test tugmasi |
| `BOT_RUNTIME_DIR` | yo‘q | `server-package/runtime` | baza, zaxiralar |
| `MONITOR_WEB_URL` | yo‘q | Docker: `http://web:8888/api/health` | |

Runtime fayllari: `privacy-config.json` (operator, aloqa, 90 kun), `operations-config.json`
(ogohlantirish kanali), `special-config.json` (maxsus dvigatel).

## 7. Ishga tushirish

### A) Linux server, systemd (hozirgi usul)
```bash
cp .env.example .env && chmod 600 .env        # tokenni yozing, WEB_DEMO_TOPUP=0, PUBLIC_URL=https://…
python3 boshqaruv.py build                     # interfeys (Node 20+)
python3 -m unittest discover -s tests          # testlar
python3 boshqaruv.py check                     # preflight: "TAYYOR" bo‘lishi kerak
python3 boshqaruv.py install-service           # web + bot + monitor, avto-start, qayta tiklanish
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile  # domenni yozing → HTTPS avtomatik
sudo systemctl reload caddy
python3 boshqaruv.py status
```

### B) Docker
```bash
cp .env.example .env && chmod 600 .env
docker compose up -d --build                   # web (127.0.0.1:8888), bot, monitor; ma'lumot: ./server-package/runtime
docker compose ps && curl -s localhost:8888/api/health
```
Oldiga HTTPS proksi (`deploy/Caddyfile`). Bot va monitorni **bitta** nusxada ishlating (polling + fayl qulfi).

### Sog‘liq
`GET /api/health` → `{"ok":true,"checks":{"db":"ok","bot":"ok|stale|unknown","backup_age_hours":…}}`;
baza ishlamasa **503**. Monitor har 30 s tekshiradi; 3 marta ketma-ket xato → Telegram kanaliga ogohlantirish, tiklanganda xabar.

### Jurnallar
`python3 boshqaruv.py logs web|bot|monitor` (journald) · `runtime/events.jsonl` (sirsiz hodisalar) · Docker: `docker compose logs -f`.

## 8. Zaxira, tiklash, orqaga qaytarish

- **Avtomatik**: monitor har soatda izchil zaxira (SQLite backup API + kod + sozlamalar, SHA-256 manifest) —
  `runtime/backups/`; 24 soatlik + 7 kunlik saqlanadi. Muhim: zaxiralarni **boshqa diskka/serverga** ham ko‘chiring (`rsync runtime/backups/ …`).
- **Qo‘lda**: `python3 boshqaruv.py backup` · `python3 boshqaruv.py verify-backup FILE`
- **Tiklash**:
  ```bash
  python3 boshqaruv.py stop
  python3 boshqaruv.py restore runtime/backups/ihujjat-….zip --yes   # avval joriy holat zaxiralanadi
  python3 boshqaruv.py start
  ```
- **Kodni orqaga qaytarish (rollback)**: zaxira arxividagi `code/` papkasi yoki `.zaxira/` dagi oldingi versiya;
  Docker'da oldingi obraz tegi (`docker compose up -d` oldingi `image:` bilan). Baza sxemasi faqat qo‘shimcha
  (`CREATE TABLE/INDEX IF NOT EXISTS`, ustun qo‘shish) — eski kod yangi bazada ishlayveradi.

## 9. Baza va migratsiyalar

Bitta SQLite (WAL, `busy_timeout=30s`), bot bilan umumiy. Migratsiyalar idempotent va xavfsiz:
faqat `CREATE … IF NOT EXISTS` va ustun qo‘shish (bot va sayt ishga tushganda o‘zi bajaradi);
**ma'lumot o‘chiruvchi migratsiya yo‘q**. Shu bosqichda sxema o‘zgarmadi. Mavjud indekslar:
`generated_documents(owner, seq)`, `UNIQUE(owner, request_key)` (takroriy Word'ga qarshi), barcha jadvallarda PK.

## 10. Ma'lum cheklovlar

- **SQLite + ThreadingHTTPServer** — o‘nlab bir vaqtdagi foydalanuvchi va minglab hujjat/kun uchun yetarli;
  juda katta yuklamada PostgreSQL + ASGI serverga o‘tish kerak (bot ham shu bazada — birgalikda ko‘chiriladi).
- Bot **polling** rejimida (webhook emas) — bitta nusxa ishlashi shart (fayl qulfi bor).
- "Shartnomani tekshirish" botda ham "tez kunda": maxfiylik siyosatida AI tahlil yo‘qligi yozilgan — siyosat o‘zgarmaguncha qo‘shilmaydi.
- Ommaviy xabarni bot jarayoni yuboradi: bot to‘xtasa navbatda kutadi.
- Hisob to‘ldirish — qo‘lda (owner/operator to‘lovni tekshirib); onlayn to‘lov (Click/Payme) integratsiyasi yo‘q.
- Tashqi xato kuzatuvi (Sentry kabi) ulanmagan — hodisalar `events.jsonl` + Telegram ogohlantirish orqali.

## 11. Ishga tushirishdan oldingi ro‘yxat

- [ ] `.env`: haqiqiy token, `WEB_DEMO_TOPUP=0`, `PUBLIC_URL=https://…`, `chmod 600 .env`
- [ ] Domen DNS → server; `deploy/Caddyfile` da domen; HTTPS ochiladi
- [ ] `python3 boshqaruv.py check` → TAYYOR
- [ ] `python3 boshqaruv.py install-service` (monitor ham) yoki `docker compose up -d`
- [ ] `/api/health` → `bot: ok`, `backup_age_hours < 2`
- [ ] Botda owner sifatida /start → yangi shartlar versiyasiga rozilik
- [ ] Saytda "Kirish" → botda tasdiqlash → "Boshqaruv" ochiladi
- [ ] Boshqaruv → Arxiv kanali: navbatdagi hujjatlarni yuklash
- [ ] Zaxiralarni tashqi joyga ko‘chirish (cron/rsync)

## 12. Yakuniy tekshiruv natijalari (2026-11-26)

Hech narsa ommaga chiqarilmadi; jonli bazaga yozilmadi (tiklash sinovi vaqtinchalik nusxada).

### PASS
| Tekshiruv | Natija |
|---|---|
| Backend testlar | `Ran 37 tests … OK` |
| Frontend testlar / typecheck / build | 8/8 pass · 0 xato · build OK |
| Frontend bundle'da token | 0 ta fayl |
| Zaxira butunligi | SHA-256: 0 nomuvofiqlik |
| Tiklash sinovi (vaqtinchalik nusxada) | `integrity_check = ok`; jadvallar soni jonli baza bilan bir xil (companies 6, documents 6, wallets 7, ledger 6, consents 4) |
| Bot ↔ veb sinxron | ikkala jarayon bitta `runtime/companies.sqlite3` ni ochgan; bot `polling`; mantiq bot klasslari orqali (testlar bilan) |
| Jonli `/api/health` | `db: ok, bot: ok` |
| Avtorizatsiya | mehmon: barcha shaxsiy/admin API → 401; soxta sessiya → 401; maxsus shablon → 401 |
| CSRF | begona `Origin` bilan yozuv → 403 |
| Path traversal | `/../.env` → SPA sahifasi, `.env` berilmaydi |
| Xavfsizlik sarlavhalari | nosniff, X-Frame-Options, Referrer-Policy, Permissions-Policy, COOP |
| Xato matnlari | ichki tafsilot oshkor qilinmaydi |
| Docker obraz | qayta build OK; konteyner `/api/health` 200, SPA 200, root bo‘lmagan foydalanuvchi |
| docker-compose.yml | YAML to‘g‘ri, 3 xizmat (web, bot, monitor) |

### FAIL (qo‘lda bajarilishi kerak)
| Tekshiruv | Holat | Tuzatish |
|---|---|---|
| Monitor xizmati | o‘rnatilmagan (`ihujjat-monitor` yo‘q) | `python3 boshqaruv.py install-service` |
| Soatlik avtomatik zaxira | **ishlamayapti** — faqat bitta qo‘lda olingan zaxira bor | monitor o‘rnatilgach o‘zi boshlanadi |
| `.env` ruxsatlari | `664` | `chmod 600 .env` |
| `WEB_DEMO_TOPUP=0` | `.env` da yo‘q → standart `1` | `.env` ga `WEB_DEMO_TOPUP=0` qo‘shing |
| Owner roziligi | eski versiya `2026-10-16.1`, joriy `2026-10-16.2` | botda /start → "O‘qidim va roziman" |
| PUBLIC_URL / domen / HTTPS | sozlanmagan | domen + `deploy/Caddyfile` + `.env` da `PUBLIC_URL` |
| `docker compose` | bu kompyuterda plagin o‘rnatilmagan — compose orqali ishga tushirish sinalmadi | `sudo apt install docker-compose-plugin` (faqat Docker usuli uchun) |

`python3 boshqaruv.py check` hozir **TAYYOR EMAS (4 muammo)** deydi. Bu tekshiruv endi qat'iy:
test to‘ldirish, `.env` ruxsatlari, PUBLIC_URL yo‘qligi va ishlamayotgan monitor production'ni to‘xtatadi.

### Xulosa
Ilova kodi, xavfsizlik, testlar va deploy fayllari tayyor. **Ommaviy ishga tushirishga hali tayyor emas**:
yuqoridagi qo‘lda bajariladigan qadamlar (ayniqsa monitor — usiz zaxira olinmaydi) va domen/HTTPS kerak.
Ulardan keyin: `python3 boshqaruv.py check` → **TAYYOR** bo‘lishi va `/api/health` da `backup_age_hours < 2` ko‘rinishi shart.

## 13. Frontend, SEO va performance bosqichi (2026-11-26)

Oldingi bo‘limlar (1–12) o‘zgarishsiz qoldi. Bu bosqichda qo‘shildi — batafsil: `FRONTEND_AUDIT.md`, `SEO_STRATEGY.md`,
`PERFORMANCE_REPORT.md`, `ACCESSIBILITY_REPORT.md`, `GOOGLE_SEARCH_CONSOLE_SETUP.md`.

**Yangi server qismlari**: `ihujjat/interfaces/http/seo.py` (har URL uchun `<head>`, prerender, 404, `X-Robots-Tag`,
`/robots.txt`, `/sitemap.xml`), serverda gzip. Baza sxemasi o‘zgarmadi; Telegram bot kodi o‘zgarmadi.

**Haqiqatda bajarilgan tekshiruvlar**

| Tekshiruv | Natija |
|---|---|
| Backend testlar (SEO testlari bilan) | `Ran 45 tests … OK` |
| Frontend testlar / typecheck / build | 8/8 · 0 xato · build OK |
| Core Web Vitals (CDP, mobil, 4× CPU) | LCP 0.64–0.69 s · CLS 0.001–0.015 · INP ≤ 40 ms |
| Lighthouse (mobil) | Performance 84–89 · Best Practices 100 · SEO 100 · Accessibility 100 (studiya) |
| axe-core WCAG 2.2 AA | 56 tekshiruv (sahifa × mavzu × kenglik) — **0 buzilish** |
| Responsiv (10 kenglik × 13 sahifa) | gorizontal toshish yo‘q |
| Status / indekslash | ommaviy 200 + index; shaxsiy `noindex, nofollow`; noma'lum 404; API `noindex` |
| Sitemap / robots | 738 URL, shaxsiy URL 0; robots faqat `/api/` ni bloklaydi |
| Public HTML'da shaxsiy ma'lumot | yo‘q (test) |

**SEO uchun qo‘shimcha qo‘lda qadamlar** (12-bo‘limdagilarga qo‘shimcha): `PUBLIC_URL` (https domen) o‘rnatilmaguncha canonical va
sitemap joriy host bilan quriladi; domen tayyor bo‘lgach — `GOOGLE_SEARCH_CONSOLE_SETUP.md`.
Ommaviy ishga tushirish holati o‘zgarmadi: 12-bo‘limdagi FAIL bandlari hali bajarilishi kerak.

## 14. Yakuniy frontend / SEO / performance / sifat bosqichi (2026-11-26)

Oldingi bo‘limlar (1–13) o‘zgarishsiz. Batafsil: `FINAL_FRONTEND_QA.md`, `FINAL_SEO_AUDIT.md`, `FINAL_PERFORMANCE_REPORT.md`,
`FINAL_ACCESSIBILITY_REPORT.md`, `FINAL_CODE_QUALITY_REPORT.md`.

**Haqiqatda bajarilgan regressiya (production build ustida)**

| Tekshiruv | Natija |
|---|---|
| Backend testlar | `Ran 47 tests … OK` (45 → 47) |
| Frontend testlar / TypeScript / ESLint | 8/8 · 0 xato · **0 xato, 0 ogohlantirish** (yangi) |
| Production build / Docker | OK · OK (konteyner: health, robots, sitemap 717, 301, 404; root bo‘lmagan foydalanuvchi) |
| E2E (haqiqiy klik/klaviatura; mehmon, foydalanuvchi, owner) | **37/37**, konsol xatosi 0, 5xx 0 |
| axe-core (WCAG 2.0–2.2 A/AA + best-practice) | yakuniy 0 buzilish (topilgan 7 tur muammo tuzatildi) |
| Responsiv: 21 marshrut × 11 kenglik (320–1920) | 231 kombinatsiya — gorizontal toshish **0** |
| Sitemap crawl | 717 URL: hammasi 200 + index + o‘z-canonical; shaxsiy 0; takror 0 |
| Xavfsizlik (jonli) | shaxsiy API mehmonga 401, soxta sessiya 401, CSRF 403, API `noindex`, public HTML'da shaxsiy satr 0, bundle'da token 0 |
| Core Web Vitals (CDP mobil 4× CPU) | LCP 0.69–0.86 s; React ilova ko‘rindi 1.86–2.21 s; CLS ≤ 0.015 |
| Lighthouse mobil (5 run median) | Perf 82–92 · BP 100 · SEO 100 (ommaviy) · desktop Perf 100 |

**Ochiq qolganlar (halol)**: mobil Lighthouse Performance 90 ga hammasida yetmadi (82–92; qolgan TBT — React DOM va animatsiya
yadrosi); haqiqiy ekran o‘quvchi sinovi bajarilmagan (qadamlar FINAL_ACCESSIBILITY_REPORT.md 5-bo‘lim).

**Ommaviy ishga tushirish holati: hali TAYYOR EMAS** — 12-bo‘limdagi bandlar o‘zgarmagan (2026-11-26 qayta tekshirildi):
monitor xizmati o‘rnatilmagan (zaxira 1 ta, avtomatik emas) · `.env` = 664 · `WEB_DEMO_TOPUP=0` yo‘q · owner roziligi eski versiyada ·
`PUBLIC_URL`/domen/HTTPS yo‘q. Ommaga chiqarish, DNS va jonli ma'lumotga hech qanday o‘zgartirish kiritilmadi.
