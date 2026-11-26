# iHujjat 3.0

Yuridik hujjatlar studiyasi (670 ta yurxizmat.uz shabloni → Word) + FinCo media studiyasi.

## Ishga tushirish

```bash
python boshqaruv.py start      # veb (http://localhost:8888) + Telegram bot (token bo'lsa)
python boshqaruv.py status
python boshqaruv.py stop
python boshqaruv.py serve      # veb-serverni shu oynada (loglar ko'rinadi)
python boshqaruv.py build      # interfeysni qayta yig'ish (Node.js kerak)
```

Ekspluatatsiya: `python boshqaruv.py check` (preflight) · `backup` · `verify-backup FILE` · `restore FILE --yes` ·
`install-service` (web + bot + monitor). Docker: `docker compose up -d --build`. To‘liq qo‘llanma: **[PRODUCTION_READINESS.md](PRODUCTION_READINESS.md)**.

Windows: `BOSHQARUV-HAMMASI.cmd` (menyu). Linux/macOS: `./BOSHQARUV-HAMMASI.sh start`.
Sozlamalar — `.env` (namuna: `.env.example`).

## Kim uchun va qanday ishlaydi

Sayt va Telegram bot — **bitta mahsulot, bitta baza, bitta hisob**. Botdagi har bir imkoniyat saytda ham bor:

| Bot | Sayt |
|---|---|
| 🔎 Qidiruv, 📂 Hujjatlar | Katalog, qidiruv (lotin/kirill), Ctrl+K |
| Hujjatni to‘ldirish, Mini App | Studiya: forma + jonli A4 ko‘rinish, qoralama avtosaqlash |
| 🏢 Firmalarim | Firmalarim + matndan rekvizit olish, bir bosishda to‘ldirish |
| 📁 Hujjatlarim | Hujjatlarim: yuklash, «nusxa asosida», **Telegramga yuborish** |
| 💳 Hisobim | Hisobim: balans, amallar tarixi, to‘ldirish yo‘riqnomasi |
| 👤 Profil, /mydata, /delete_data, /withdraw | Profil va maxfiylik sahifasi |
| 🔐 Maxsus bo‘lim | Maxsus bo‘lim: so‘rov → tasdiq → bepul shartnomalar (ijrochi tanlanadi) |
| 🛠 Admin paneli | Boshqaruv: statistika, **shablon yuklash** (DOCX `{{Maydon}}`), foydalanuvchilar |
| 👑 Owner paneli | Adminlar va huquqlar, balans to‘ldirish, ommaviy xabar, maxsus kirishlar, arxiv kanali, maxfiylik murojaatlari |

- **Mehmon** (kirishsiz): katalog, qidiruv, shablonni to‘ldirish, jonli ko‘rinish, matndan rekvizit olish.
- **Kirish**: saytda «Kirish» → `t.me/<bot>?start=weblogin_…` → botda kod va brauzer ko‘rsatiladi →
  «Ha, men kiryapman» → sayt o‘zi yangilanadi. Havolani bosishning o‘zi yetarli emas — aniq tasdiq kerak.
- **Huquqlar** bot qoidalari bilan tekshiriladi: owner — hammasi; admin — shablonlar va statistika;
  balans / ommaviy xabar / maxsus kirishlar — owner alohida beradi. UI faqat ko‘rinishni boshqaradi.
- **Maxfiylik**: rozilik qaytarib olinsa, yangi hujjat, firma va profil yozish to‘xtaydi (o‘qish mumkin);
  shartlar matni — botdagi aynan o‘sha versiya.
- **Yetkazish**: saytda yaratilgan Word darhol yuklanadi; nusxasi fonda arxiv kanaliga va (xohlasa) bot chatiga yuboriladi.
- **Ommaviy xabar** saytda navbatga qo‘yiladi, yuborishni bot jarayoni bajaradi (Telegram limitlari hisobga olinadi).
- Xavfsizlik: HttpOnly sessiya (30 kun, bazada faqat SHA-256), kirish so‘rovlari cheklangan,
  yozuvchi so‘rovlarda Origin tekshiruvi (CSRF), xavfsizlik sarlavhalari.
- Test to‘ldirish (`WEB_DEMO_TOPUP=1`) faqat bot egasi uchun; boshqalar to‘lovdan keyin owner/admin orqali.

## Arxitektura

### Backend — `ihujjat/` (Hexagonal / Ports & Adapters)

```
domain/          models.py, errors.py, ports.py   — sof qoidalar, tashqi bog'liqliksiz
application/     catalog.py, studio.py, account.py, admin.py, auth.py — use-case servislari
infrastructure/  templates.py      shablon dvigatellari (Strategy: LeaseTemplate, SpecTemplate)
                 catalog_source.py yurxizmat.uz rasmiy toifalar daraxti
                 repositories.py   SQLite (bot bilan umumiy baza) — UnitOfWork har oqimga
                 requisites.py     rekvizit matnini ajratish
                 platform.py       bot xizmatlari fasadi (huquqlar, maxsus bo‘lim, xabar, maxfiylik)
                 telegram.py       Bot API gateway (token hech qachon logga tushmaydi)
                 delivery.py       arxiv kanali va chatga fonda yetkazish
interfaces/http/ router.py (deklarativ), controllers.py (REST), server.py (API + SPA)
ops/supervisor.py  jarayonlar boshqaruvi (Windows/Linux)
bootstrap.py     composition root — barcha bog'liqliklar faqat shu yerda ulanadi
```

`server-package/app/` (Telegram bot va shablon dvigateli) o'zgartirilmagan — backend uni
adapterlar orqali domen kutubxonasi sifatida ishlatadi.

### Frontend — `frontend/src/` (Feature-Sliced Design)

```
app/       App, marshrutlar, dizayn tokenlari (styles.css)
pages/     dashboard, catalog, studio, companies, archive, wallet, media/*
widgets/   app-shell, command-palette (Ctrl+K), document-preview (A4), template-form, teleprompter
features/  company-form, company-autofill, requisite-import, wallet-topup, document-draft,
           tax-calculator, content-score
entities/  catalog, template, company, wallet, archive, user, episode, competitor
shared/    api (http + query kesh), lib (router, utils), ui (primitivlar, modal/toast), config
```

Qoida: har qatlam faqat o'zidan pastdagilarni import qiladi.

## REST API

| Metod | Yo'l | Vazifa |
|---|---|---|
| GET | `/api/catalog/tree`, `/api/catalog/documents?q=&node=&page=` | katalog va qidiruv |
| GET | `/api/templates/{id}` | maydonlar, guruhlar, tomonlar |
| POST | `/api/templates/{id}/preview` · `/validate` · `/autofill` · `/generate` | studiya |
| GET/POST/PUT/DELETE | `/api/companies[/{id}]` | firmalar |
| POST | `/api/requisites/parse` | matndan rekvizitlar |
| GET | `/api/archive`, `/api/archive/{seq}`, `/api/archive/{seq}/download` | arxiv |
| GET/POST | `/api/wallet`, `/api/wallet/topup` | hamyon |
| POST | `/api/archive/{seq}/telegram` | hujjatni bot chatiga yuborish |
| GET/PUT | `/api/profile` | shaxsiy profil |
| GET/POST | `/api/privacy`, `/api/privacy/requests` | rozilik holati, o‘chirish / qaytarish murojaati |
| GET/POST | `/api/special`, `/api/special/request` | maxsus bo‘lim |
| GET | `/api/legal/{privacy,terms}` | shartlar (botdagi versiya) |
| * | `/api/admin/{overview,users,credit,templates,admins,broadcasts,special,archive,privacy}` | boshqaruv paneli |

Xatolar: `{"ok": false, "error", "code", "fields": {maydon: xabar}}` — 400/402/404/405/413/422/500.

## Testlar

```bash
python -m unittest discover -s tests -v     # backend (vaqtinchalik bazada)
cd frontend && npm test && npm run typecheck
cd frontend && npm run lint:setup && npm run lint   # ESLint (alohida toolchain: tools/lint)
```

Eski versiya: `.zaxira/eski-versiya-2026-11-19.tar.gz`, baza nusxasi: `.zaxira/companies.sqlite3.bak`.
