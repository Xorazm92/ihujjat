# iHujjat — Kod sifati hisoboti

> 2026-11-26. Barcha buyruqlar haqiqatda ishga tushirilgan.

## 1. ESLint

**Muammo:** loyiha **TypeScript 7.0** (native/Go kompilyator) ishlatadi — uning npm paketida klassik TypeScript JS API yo‘q
(`createSourceFile`, `createProgram` = `undefined`). `typescript-eslint` aynan shu API'ga tayanadi. npm `overrides` bilan peer
bog‘liqlikni ajratish urinib ko‘rildi — npm peer'ni ildizdagi TypeScript 7 bilan hal qilgani uchun rad etdi (ERESOLVE).

**Yechim:** linter uchun alohida, izolyatsiya qilingan toolchain — `frontend/tools/lint/` (o‘z `package.json` va `package-lock.json`):
ESLint 9.17, `@eslint/js`, `typescript-eslint` 8.18 (parser uchun TypeScript 5.7.3), `eslint-plugin-react-hooks` 5.1, `globals`.
Loyihaning tip tekshiruvi TypeScript 7 bilan qoladi; loyiha bog‘liqliklari o‘zgarmadi.

```bash
cd frontend
npm run lint:setup   # bir marta (CI'da ham): npm ci --prefix tools/lint
npm run lint         # eslint --max-warnings=0 src vite.config.ts
```

**Qoidalar** (`tools/lint/eslint.config.js`, flat config): `@eslint/js` recommended, `typescript-eslint` recommended,
`react-hooks` recommended (hook qoidalari, eskirgan bog‘liqliklar), ishlatilmagan o‘zgaruvchi/import (`_` prefiksi — ataylab),
`consistent-type-imports`, `eqeqeq`, `no-console` (warn/error ruxsat), `prefer-const`, va **`no-restricted-imports`: `motion/react` ni
to‘g‘ridan-to‘g‘ri import qilish taqiqlangan** (yengil LazyMotion rejimi buzilmasligi uchun; faqat `shared/ui/motion*` da ruxsat).
Hech qanday qoida global o‘chirilmagan.

**Natija:** birinchi ishga tushirishda **21 ta muammo** — 20 ta faqat tip sifatida ishlatilgan import (`--fix` bilan `import type`),
1 ta haqiqiy: `utils.ts` da ko‘rinmas NBSP belgisi regex ichida → ` ` escape. Yakuniy: **0 xato, 0 ogohlantirish**
(`--max-warnings=0`). CI (`.github/workflows/ci.yml`) ga `lint:setup` + `lint` qo‘shildi.

## 2. TypeScript

`tsc --noEmit` (TypeScript 7.0.2, `strict`, `noUnusedLocals`, `noUnusedParameters`) — **0 xato**.
Tip yordamida mustahkamlangan: `ProgressBar.label` majburiy (nomsiz progressbar kompilyatsiya bo‘lmaydi).

## 3. Testlar va build

| Buyruq | Natija |
|---|---|
| `python3 -m unittest discover -s tests` | **47/47 OK** (oldin 45; +2 SEO: thin bo‘limlar, 301) |
| `npm test` | **8/8** |
| `npm run lint` | **0/0** |
| `npm run typecheck` | **0 xato** |
| `npm run build` | OK; dastlabki yuklash 146.4 KB gzip |
| `docker build` | OK; konteyner: health 200, robots/sitemap 200 (717 URL), `/catalog/` 301, 404, foydalanuvchi `ihujjat` (root emas) |
| E2E (CDP, production build) | **37/37**, konsol xatosi 0 |
| Frontend bundle'da token | 0 ta fayl |

## 4. Arxitektura qoidalari (saqlandi)

Feature-Sliced Design qatlamlari; animatsiya faqat `shared/ui/motion` orqali (lint bilan majburlangan); SEO metadata `shared/lib/seo`
va serverda `interfaces/http/seo.py` — bir xil qoidalar (thin bo‘lim ≥3, noindex turlari) ikkala tomonda.
