/** Bosh sahifa — vitrina: 3D hero, bo‘lim doiralari, mashhur shablonlar, davom ettirish, qanday ishlaydi, media banner. */
import {
  Archive, ArrowRight, Building2, CheckCircle2, ChevronDown, Clapperboard, Coins, Download, Eye, FileDown, Gift, KeyRound, LayoutGrid,
  Lock, MousePointerClick, PenLine, Play, Search, Send, ShieldCheck, Sparkles, Timer,
} from 'lucide-react';
import { useMemo } from 'react';
import { useCatalogTree, useDocument, useFavorites, useRecent } from '@/entities/catalog';
import { DocCard, SECTION_VISUAL, sectionStyle } from '@/entities/catalog/ui';
import { download } from '@/entities/archive';
import { openLogin, useMe, useSession } from '@/entities/user';
import { listDrafts } from '@/features/document-draft';
import { openLegal } from '@/features/legal';
import { PUBLIC_ROBOTS, SITE, useSeo } from '@/shared/lib/seo';
import { Link, navigate } from '@/shared/lib/router';
import { formatNumber, relativeDay, useMediaQuery } from '@/shared/lib/utils';
import { CountUp, motion, Reveal, Tilt } from '@/shared/ui/motion';
import { Deferred } from '@/shared/ui/deferred';
import { Button, Skeleton } from '@/shared/ui/primitives';
import { Container } from '@/widgets/app-shell';
import { Hero3D } from '@/widgets/hero-3d';
import { FREE_DOCUMENTS } from '@/shared/lib/pricing';

const FEATURES = [
  { icon: Eye, title: 'Jonli A4 ko‘rinish', text: 'Har bir kiritilgan qiymat hujjat matnida darhol ko‘rinadi. Bo‘sh yoki xato maydonni bosing — forma o‘sha joyga olib boradi.' },
  { icon: Building2, title: 'Rekvizitlar bir bosishda', text: 'Firmani bir marta saqlang yoki soliq.uz matnini joylang — STIR, hisob raqami, MFO va rahbar kerakli tarafga qo‘yiladi.' },
  { icon: CheckCircle2, title: 'Xatolar oldindan aniqlanadi', text: 'STIR 9 raqam, MFO 5 raqam, hisob raqami 20 raqam, sanalar — Word yaratishdan oldin tekshiriladi.' },
  { icon: Timer, title: 'Qoralama avtomatik saqlanadi', text: 'Sahifani yopsangiz ham to‘ldirganlaringiz yo‘qolmaydi — qaytib kelganda davom ettirasiz.' },
  { icon: Archive, title: 'Arxiv va yagona raqam', text: 'Har bir hujjat HJ-raqam bilan saqlanadi: qayta yuklash bepul, eski hujjat asosida yangisini tez tuzish mumkin.' },
  { icon: Sparkles, title: 'Lotin va kirill qidiruv', text: '«ijara» yoki «ижара» — qanday yozsangiz ham kerakli shablon topiladi, xato yozilganda ham.' },
];

const TRUST = [
  { icon: KeyRound, title: 'Parolsiz kirish', text: 'Telegram orqali, kod bilan qo‘lda tasdiqlanadi — havolaning o‘zi bilan hisobga kirib bo‘lmaydi.' },
  { icon: Lock, title: 'Faqat siz ko‘rasiz', text: 'Hujjat va firmalaringiz boshqa foydalanuvchilarga, qidiruv tizimlariga ko‘rinmaydi.' },
  { icon: Timer, title: '90 kunlik saqlash', text: 'Yaratilgan hujjatlar va javoblar 90 kundan keyin avtomatik tozalanadi. Faylni o‘zingizda saqlang.' },
  { icon: ShieldCheck, title: 'Nazorat sizda', text: 'Profil sahifasida saqlangan ma’lumotlarni ko‘rasiz, o‘chirishni so‘raysiz yoki rozilikni qaytarasiz.' },
];

const FAQ = [
  { q: 'iHujjat nima?', a: 'O‘zbekiston qonunchiligi asosidagi rasmiy (yurxizmat.uz) yuridik hujjat shablonlari xizmati: shartnoma, ariza, buyruq, ishonchnoma va boshqalarni onlayn to‘ldirib, Word (.docx) formatida olasiz.' },
  { q: 'Ro‘yxatdan o‘tish kerakmi?', a: 'Shablonni ko‘rish, to‘ldirish va jonli ko‘rish uchun — yo‘q. Word faylini olish, firmalarni saqlash va arxiv uchun Telegram orqali kirasiz; parol kerak emas.' },
  { q: 'Qancha turadi?', a: `Dastlabki ${FREE_DOCUMENTS} ta hujjat bepul. Keyin har bir yangi Word hujjat 1 000 Ucoin (1 Ucoin = 1 so‘m). Arxivdagi hujjatni qayta yuklash bepul.` },
  { q: 'Hujjat qaysi tilda bo‘ladi?', a: 'Hujjat matni rasmiy shablondagi kabi (o‘zbek tili, kirill yozuvi). Sayt interfeysi va maydon nomlari lotin yozuvida.' },
  { q: 'Ma’lumotlarim qayerda saqlanadi?', a: 'Xizmat bazasida, faqat sizning hisobingizga bog‘langan holda. Yaratilgan hujjatlar 90 kundan keyin tozalanadi. Batafsil — Maxfiylik siyosatida.' },
  { q: 'Bu yuridik maslahat o‘rnini bosadimi?', a: 'Yo‘q. iHujjat — shablon asosida hujjat tayyorlash vositasi. Muhim bitimlardan oldin hujjat mazmunini tekshiring va zarur bo‘lsa yurist bilan maslahatlashing.' },
];

function CardById({ id }: { id: string }) {
  const { data } = useDocument(id);
  const tree = useCatalogTree();
  if (!data) return <Skeleton className="aspect-[4/5] rounded-3xl" />;
  return <DocCard doc={data} sectionTitle={tree.byId.get(data.node)?.title} />;
}

function SectionHead({ title, sub, to, link, id }: { title: string; sub?: string; to?: string; link?: string; id?: string }) {
  return (
    <div className="mb-6 flex items-end justify-between gap-4">
      <div>
        <h2 id={id} className="display text-2xl font-semibold sm:text-[32px]">{title}</h2>
        {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
      </div>
      {to && <Link to={to} className="group flex shrink-0 items-center gap-1 text-sm font-semibold text-ink hover:text-brand">{link}<ArrowRight className="size-4 transition-transform group-hover:translate-x-1" /></Link>}
    </div>
  );
}

export function DashboardPage() {
  const { data: me } = useMe();
  const { guest } = useSession();
  const tree = useCatalogTree();
  const favorites = useFavorites();
  const recent = useRecent();
  const drafts = useMemo(() => listDrafts().filter((d) => d.filled > 0).slice(0, 4), []);
  const popular = (tree.data?.featured ?? []).slice(0, 8);
  const titleOf = (id: string) => recent.items.find((r) => r.id === id)?.title ?? `Hujjat № ${id}`;
  const roots = tree.data?.roots ?? [];
  const total = tree.data?.total ?? 670;
  const showHeroArt = useMediaQuery('(min-width: 768px)');
  useSeo({
    title: `${SITE} — shartnoma, ariza va buyruq shablonlari onlayn | Word`,
    description: `${total} ta rasmiy yuridik hujjat shabloni: shartnoma, ariza, buyruq, ishonchnoma. Onlayn to‘ldiring, firma rekvizitlarini bir bosishda qo‘ying va Word faylini oling. 5 ta hujjat bepul.`,
    canonical: '/', robots: PUBLIC_ROBOTS,
  });

  return (
    <>
      {/* HERO */}
      <section className="band relative overflow-hidden">
        <div aria-hidden className="absolute -left-40 top-20 size-96 rounded-full bg-deep/10 blur-3xl" />
        <Container className="relative grid items-center gap-6 py-10 lg:grid-cols-[1.05fr_1fr] lg:py-14">
          <div>
            <motion.p initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
              className="inline-flex items-center gap-2 rounded-full bg-surface px-3 py-1.5 text-xs font-semibold text-brand shadow-card">
              <span className="size-2 animate-pulse rounded-full bg-brand" />{formatNumber(tree.data?.total ?? 670)} ta rasmiy shablon · yurxizmat.uz
            </motion.p>
            {/* LCP elementi: animatsiyasiz, darhol chiziladi */}
            <h1 className="display mt-5 text-[36px] font-semibold leading-[1.06] text-ink min-[400px]:text-[40px] sm:text-[60px]">
              Har qanday yuridik hujjat — <span className="italic text-brand">3 daqiqada</span>
            </h1>
            <p className="mt-5 max-w-xl text-[17px] leading-relaxed text-muted">
              {formatNumber(total)} ta rasmiy shablon: shartnoma, ariza, buyruq va ishonchnomalarni tanlang, firmangiz rekvizitlarini
              bir bosishda qo‘ying, jonli ko‘rinishda tekshiring va tayyor Word faylni oling.
            </p>
            <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.24 }} className="mt-7 flex flex-wrap gap-3">
              <Button variant="primary" size="lg" icon={Search} onClick={() => navigate('/catalog')} className="shine">Shablon tanlash</Button>
              {guest
                ? <Button size="lg" onClick={() => openLogin()}>Telegram orqali kirish</Button>
                : <Button size="lg" icon={PenLine} onClick={() => navigate('/studio/2703')}>Namunani sinash</Button>}
            </motion.div>
            <motion.dl initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }} className="mt-9 flex flex-wrap gap-x-10 gap-y-4">
              {[[tree.data?.total ?? 670, 'shablon'], [FREE_DOCUMENTS, 'bepul hujjat'], guest ? [6, 'hujjat turi'] : [me?.documents_count ?? 0, 'siz yaratgan']].map(([v, l]) => (
                <div key={l as string}><dt className="display text-3xl font-semibold"><CountUp value={v as number} /></dt><dd className="text-sm text-muted">{l}</dd></div>
              ))}
            </motion.dl>
          </div>
          {/* Bezak 3D sahna — planshet/desktopda; telefonda mazmun birinchi (asosiy oqim va scroll yengil) */}
          {showHeroArt && <Hero3D />}
        </Container>
      </section>

      {/* BO‘LIM DOIRALARI */}
      <Container className="py-14">
        <Reveal><SectionHead title="Bo‘limlar bo‘yicha" sub="Rasmiy toifalar daraxti — kerakli hujjatni tez toping" to="/catalog" link="Barcha shablonlar" /></Reveal>
        <div className="grid grid-cols-3 gap-4 sm:grid-cols-6 sm:gap-6">
          {roots.map((id, i) => {
            const n = tree.byId.get(id);
            const V = SECTION_VISUAL[id] ?? { icon: LayoutGrid, label: n?.title ?? id };
            return n && (
              <Reveal key={id} delay={i * 0.06}>
                <Link to={`/catalog?node=${id}`} className="group flex flex-col items-center text-center" style={sectionStyle(id)}>
                  <Tilt max={14} scale={1.06} glare={false} className="w-full">
                    <div className="relative mx-auto grid aspect-square w-full max-w-[150px] place-items-center rounded-full bg-[var(--sec)] text-[var(--sec-ink)] shadow-card transition-shadow group-hover:shadow-lift">
                      <div className="absolute inset-[14%] rounded-full bg-white/30" />
                      <V.icon className="relative size-10 transition-transform duration-500 group-hover:scale-110 sm:size-12" style={{ transform: 'translateZ(40px)' }} strokeWidth={1.6} />
                    </div>
                  </Tilt>
                  <span className="mt-3 text-sm font-semibold group-hover:underline">{V.label}</span>
                  <span className="text-xs text-faint">{n.count} ta</span>
                </Link>
              </Reveal>
            );
          })}
        </div>
      </Container>

      {/* Ekrandan pastdagi bo‘limlar — birinchi chizishdan keyin (mobil TBT) */}
      <Deferred minHeight={2400}>
      {/* DAVOM ETTIRISH + KABINET */}
      {(drafts.length > 0 || (me && me.recent.length > 0)) && (
        <Container className="pb-14">
          <div className={`grid gap-5 ${drafts.length > 0 && me && me.recent.length > 0 ? 'lg:grid-cols-2' : ''}`}>
            {drafts.length > 0 && (
              <Reveal className="card min-w-0 p-6">
                <p className="display text-xl font-semibold">Davom ettiring</p>
                <p className="text-sm text-muted">Saqlangan qoralamalar</p>
                <div className="mt-4 space-y-1">
                  {drafts.map((d) => (
                    <Link key={d.id} to={`/studio/${d.id}`} className="group flex items-center gap-3 rounded-2xl px-3 py-2.5 hover:bg-sunken">
                      <span className="grid size-9 place-items-center rounded-full bg-brand-soft text-brand"><PenLine className="size-4" /></span>
                      <span className="min-w-0 flex-1 truncate text-sm font-medium">{titleOf(d.id)}</span>
                      <span className="text-xs text-faint">{d.filled} maydon · {relativeDay(new Date(d.saved_at).toISOString())}</span>
                      <ArrowRight className="size-4 text-faint transition-transform group-hover:translate-x-1" />
                    </Link>
                  ))}
                </div>
              </Reveal>
            )}
            {me && me.recent.length > 0 && (
              <Reveal delay={0.08} className="card min-w-0 p-6">
                <div className="flex items-end justify-between">
                  <div><p className="display text-xl font-semibold">Oxirgi hujjatlaringiz</p><p className="text-sm text-muted">Istalgan vaqtda qayta yuklab oling</p></div>
                  <Link to="/archive" className="text-sm font-semibold hover:text-brand">Barchasi</Link>
                </div>
                <div className="mt-4 space-y-1">
                  {me.recent.slice(0, 4).map((d) => (
                    <div key={d.seq} className="flex items-center gap-3 rounded-2xl px-3 py-2.5 hover:bg-sunken">
                      <span className="grid size-9 place-items-center rounded-full bg-deep-soft text-deep"><FileDown className="size-4" /></span>
                      <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{d.title}</p><p className="font-mono text-[11px] text-faint">{d.document_id} · {relativeDay(d.created_at)}</p></div>
                      <button type="button" onClick={() => download(d.seq)} className="grid size-9 place-items-center rounded-full hover:bg-surface" aria-label="Yuklab olish"><Download className="size-4" /></button>
                    </div>
                  ))}
                </div>
              </Reveal>
            )}
          </div>
        </Container>
      )}

      {/* MASHHUR / SEVIMLI */}
      <section className="band py-14">
        <Container>
          <Reveal><SectionHead title={favorites.ids.length ? 'Sevimlilaringiz' : 'Mashhur shablonlar'}
            sub={favorites.ids.length ? '♥ bosilgan hujjatlar' : 'Tadbirkorlar eng ko‘p tayyorlaydigan hujjatlar'} to="/catalog" link="Katalog" /></Reveal>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4 sm:gap-6">
            {(favorites.ids.length ? favorites.ids.slice(0, 8) : popular).map((id, i) => (
              <Reveal key={id} delay={(i % 4) * 0.06} className="h-full"><CardById id={id} /></Reveal>
            ))}
          </div>
        </Container>
      </section>

      {/* OXIRGI KO‘RILGANLAR */}
      {recent.items.length > 1 && (
        <Container className="py-14">
          <Reveal><SectionHead title="Yaqinda ko‘rilganlar" /></Reveal>
          <div className="no-scrollbar -mx-4 flex snap-x gap-4 overflow-x-auto px-4 pb-4 sm:gap-6">
            {recent.items.slice(0, 10).map((r) => <div key={r.id} className="w-[220px] shrink-0 snap-start sm:w-[260px]"><CardById id={r.id} /></div>)}
          </div>
        </Container>
      )}

      {/* QANDAY ISHLAYDI */}
      <Container className="py-14">
        <Reveal><SectionHead title="Qanday ishlaydi?" sub="Uch qadam — va hujjat tayyor" /></Reveal>
        <div className="grid gap-5 md:grid-cols-3">
          {[
            { icon: MousePointerClick, title: 'Shablonni tanlang', text: '670 ta rasmiy hujjat orasidan qidiring — lotin yoki kirill yozuvida.', tone: 'bg-brand-soft text-brand' },
            { icon: Building2, title: 'Rekvizitlarni qo‘ying', text: 'Saqlangan firmadan yoki soliq.uz matnidan — bir bosishda to‘g‘ri tarafga.', tone: 'bg-deep-soft text-deep' },
            { icon: FileDown, title: 'Word faylni oling', text: 'Jonli A4 ko‘rinishda tekshiring va .docx faylni yuklab oling. Arxivda saqlanadi.', tone: 'bg-coin-soft text-coin' },
          ].map((s, i) => (
            <Reveal key={s.title} delay={i * 0.1} className="h-full">
              <Tilt max={6} className="h-full">
                <div className="card relative h-full overflow-hidden p-7">
                  <span className="display absolute -right-2 -top-6 text-[120px] font-bold leading-none text-sunken">{i + 1}</span>
                  <span className={`relative grid size-14 place-items-center rounded-2xl ${s.tone}`}><s.icon className="size-7" /></span>
                  <p className="display relative mt-5 text-xl font-semibold">{s.title}</p>
                  <p className="relative mt-2 text-sm leading-relaxed text-muted">{s.text}</p>
                </div>
              </Tilt>
            </Reveal>
          ))}
        </div>
      </Container>

      {/* IMKONIYATLAR */}
      <section className="band py-14" aria-labelledby="features-title">
        <Container>
          <Reveal><SectionHead id="features-title" title="Nima uchun iHujjat?" sub="Hujjat tayyorlashdagi eng ko‘p vaqt oladigan ishlar avtomatlashtirilgan" /></Reveal>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <Reveal key={f.title} delay={(i % 3) * 0.06} className="h-full">
                <div className="card h-full p-6">
                  <span className="grid size-11 place-items-center rounded-2xl bg-deep-soft text-deep"><f.icon className="size-5" aria-hidden /></span>
                  <h3 className="mt-4 text-[17px] font-semibold">{f.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">{f.text}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </Container>
      </section>

      {/* TELEGRAM + NARX */}
      <Container className="py-14">
        <div className="grid gap-5 lg:grid-cols-2">
          <Reveal className="h-full">
            <section aria-labelledby="tg-title" className="card flex h-full flex-col p-7">
              <span className="grid size-12 place-items-center rounded-2xl bg-[#1a7cab] text-white"><Send className="size-6" aria-hidden /></span>
              <h2 id="tg-title" className="display mt-5 text-2xl font-semibold">Sayt va Telegram bot — bitta hisob</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted">
                Parol kerak emas: saytga Telegram orqali kirasiz, botda kod bilan tasdiqlaysiz. Botda yaratilgan firmalar,
                hujjatlar va balans saytda ham ko‘rinadi — va aksincha. Tayyor hujjatni bot chatingizga ham yuborish mumkin.
              </p>
              <ul className="mt-5 space-y-2 text-sm">
                {['Kirish: Telegram → kodni tekshirish → «Ha, men kiryapman»', 'Firmalar, hujjatlar va Ucoin balansi umumiy', 'Hujjat nusxasi bot chatiga bir bosishda'].map((t) => (
                  <li key={t} className="flex gap-2.5"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok" aria-hidden />{t}</li>
                ))}
              </ul>
              <div className="mt-auto pt-6">
                {guest ? <Button variant="primary" icon={Send} onClick={() => openLogin()}>Telegram orqali kirish</Button>
                  : <Button icon={Archive} onClick={() => navigate('/archive')}>Hujjatlarim</Button>}
              </div>
            </section>
          </Reveal>
          <Reveal delay={0.08} className="h-full">
            <section aria-labelledby="price-title" className="card flex h-full flex-col bg-coin-soft p-7">
              <span className="grid size-12 place-items-center rounded-2xl bg-surface text-coin"><Coins className="size-6" aria-hidden /></span>
              <h2 id="price-title" className="display mt-5 text-2xl font-semibold">Narx — oddiy va shaffof</h2>
              <dl className="mt-5 grid grid-cols-2 gap-4">
                <div className="rounded-2xl bg-surface p-4"><dt className="text-xs text-muted">Dastlabki hujjatlar</dt><dd className="display mt-1 text-3xl font-semibold">{FREE_DOCUMENTS} ta bepul</dd></div>
                <div className="rounded-2xl bg-surface p-4"><dt className="text-xs text-muted">Keyingi har bir Word</dt><dd className="display mt-1 text-3xl font-semibold">1 000 <span className="text-base">Ucoin</span></dd></div>
              </dl>
              <ul className="mt-5 space-y-2 text-sm">
                {['1 Ucoin = 1 so‘m', 'To‘ldirish va jonli ko‘rish — bepul, kirishsiz', 'Arxivdagi hujjatni qayta yuklash — bepul'].map((t) => (
                  <li key={t} className="flex gap-2.5"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok" aria-hidden />{t}</li>
                ))}
              </ul>
              {me && (
                <p className="mt-auto pt-6 text-sm">
                  Balansingiz: <b className="tabular-nums">{formatNumber(me.wallet.balance)} Ucoin</b> · <Gift className="inline size-4 text-ok" aria-hidden /> {me.wallet.free_left} ta bepul ·{' '}
                  <Link to="/wallet" className="font-semibold text-coin underline-offset-2 hover:underline">Hisobim</Link>
                </p>
              )}
            </section>
          </Reveal>
        </div>
      </Container>

      {/* XAVFSIZLIK */}
      <section className="band py-14" aria-labelledby="trust-title">
        <Container className="grid items-center gap-8 lg:grid-cols-[1fr_1.4fr]">
          <Reveal>
            <span className="grid size-12 place-items-center rounded-2xl bg-ok-soft text-ok"><ShieldCheck className="size-6" aria-hidden /></span>
            <h2 id="trust-title" className="display mt-5 text-2xl font-semibold sm:text-[32px]">Ma’lumotlaringiz — faqat sizniki</h2>
            <p className="mt-3 text-sm leading-relaxed text-muted">
              Hujjatlar, firmalar va javoblar faqat sizning hisobingizda ko‘rinadi. Qanday ma’lumot saqlanishi va qancha vaqt
              turishi maxfiylik siyosatida ochiq yozilgan.
            </p>
            <div className="mt-5 flex flex-wrap gap-2">
              <Button size="sm" variant="ghost" icon={Lock} onClick={() => openLegal('privacy')}>Maxfiylik siyosati</Button>
              <Button size="sm" variant="ghost" icon={FileDown} onClick={() => openLegal('terms')}>Foydalanish shartlari</Button>
            </div>
          </Reveal>
          <div className="grid gap-4 sm:grid-cols-2">
            {TRUST.map((t, i) => (
              <Reveal key={t.title} delay={i * 0.06} className="h-full">
                <div className="card h-full p-5">
                  <t.icon className="size-5 text-deep" aria-hidden />
                  <h3 className="mt-3 font-semibold">{t.title}</h3>
                  <p className="mt-1 text-sm leading-relaxed text-muted">{t.text}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </Container>
      </section>

      {/* SAVOLLAR */}
      <Container className="py-14">
        <section aria-labelledby="faq-title" className="mx-auto max-w-3xl">
          <h2 id="faq-title" className="display text-center text-2xl font-semibold sm:text-[32px]">Ko‘p so‘raladigan savollar</h2>
          <div className="mt-8 divide-y divide-line rounded-3xl border border-line bg-surface">
            {FAQ.map((f) => (
              <details key={f.q} className="group px-5 sm:px-6">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 py-4 text-[15px] font-semibold [&::-webkit-details-marker]:hidden">
                  {f.q}<ChevronDown className="size-5 shrink-0 text-faint transition-transform group-open:rotate-180" aria-hidden />
                </summary>
                <p className="pb-5 text-sm leading-relaxed text-muted">{f.a}</p>
              </details>
            ))}
          </div>
        </section>
      </Container>

      {/* CTA */}
      <Container className="pb-14">
        <section className="relative overflow-hidden rounded-3xl bg-deep px-6 py-12 text-center text-white sm:px-12 dark:text-[#0d1f1e]">
          <h2 className="display text-3xl font-semibold sm:text-4xl">Birinchi hujjatingizni hozir tayyorlang</h2>
          <p className="mx-auto mt-3 max-w-xl text-sm opacity-85">Ro‘yxatdan o‘tish shart emas: shablonni oching, to‘ldiring va natijani ko‘ring. Word fayl uchun — Telegram orqali kirish.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/catalog" className="inline-flex h-12 items-center gap-2 rounded-full bg-white px-6 text-[15px] font-semibold text-deep hover:opacity-90"><Search className="size-4" aria-hidden />Shablon tanlash</Link>
            <Link to="/studio/2703" className="inline-flex h-12 items-center gap-2 rounded-full border-2 border-white/60 px-6 text-[15px] font-semibold hover:bg-white/10 dark:border-[#0d1f1e]/40">Namunani sinash</Link>
          </div>
        </section>
      </Container>

      {/* FinCo media — faqat egasi uchun (ichki kontent studiyasi) */}
      {me?.is_owner && (
        <Container className="pb-6">
          <Link to="/media/course" className="group relative flex min-h-[200px] overflow-hidden rounded-3xl bg-gradient-to-br from-[#3b1b55] via-[#6a2f8a] to-[#8f3a5f] p-8 text-white shadow-lift">
            <div className="relative z-10 max-w-md">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-white/80">FinCo media studiyasi</p>
              <p className="display mt-3 text-3xl font-semibold leading-tight">10 ta master video — ssenariydan teleprompterga</p>
              <span className="mt-5 inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-semibold text-[#3b1b55]">Kursni ochish<ArrowRight className="size-4 transition-transform group-hover:translate-x-1" /></span>
            </div>
            <div className="absolute -right-10 top-1/2 hidden -translate-y-1/2 sm:block">
              <div className="grid size-48 place-items-center rounded-full bg-white/10 ring-1 ring-white/20"><div className="grid size-24 place-items-center rounded-full bg-white text-[#6a2f8a]"><Play className="ml-1 size-10 fill-current" aria-hidden /></div></div>
            </div>
            <Clapperboard className="absolute bottom-6 right-6 size-10 text-white/20" aria-hidden />
          </Link>
        </Container>
      )}
      </Deferred>
    </>
  );
}
