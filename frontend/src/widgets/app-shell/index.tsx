/**
 * Sayt qobig‘i (marketplace uslubi): logotip + katta qidiruv + kabinet ikonkalari,
 * ostida bo‘limlar qatori va mega-menyu; pastda keng footer; mobilda drawer va pastki menyu.
 */
import { AnimatePresence, motion } from '@/shared/ui/motion';
import {
  Archive, Building2, ChevronDown, Clapperboard, Coins, LayoutGrid, Menu, Moon, Plus, Search, ShieldAlert, Sun, X,
} from 'lucide-react';
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from 'react';
import { SECTION_VISUAL, sectionStyle } from '@/entities/catalog/ui';
import { useCatalogTree } from '@/entities/catalog';
import { botLink, openLogin, useSession } from '@/entities/user';
import { UserMenu } from '@/features/auth';
import { TopupModal } from '@/features/wallet-topup';
import { canSee, NAVIGATION } from '@/shared/config/navigation';
import { openLegal } from '@/features/legal';
import { Link, navigate, useLocation } from '@/shared/lib/router';
import { cn, formatNumber, modKey, useMediaQuery } from '@/shared/lib/utils';
import { IconButton } from '@/shared/ui/primitives';

function Logo() {
  return (
    <Link to="/" className="group flex shrink-0 items-center gap-2" aria-label="iHujjat — bosh sahifa">
      <span className="relative grid size-10 place-items-center" style={{ perspective: 200 }}>
        <span className="absolute inset-0 rotate-6 rounded-xl bg-deep transition-transform duration-500 group-hover:rotate-12" />
        <span className="absolute inset-0 -rotate-3 rounded-xl bg-brand shadow-md transition-transform duration-500 group-hover:-rotate-6" />
        <span className="display relative text-lg font-bold italic text-white dark:text-[#1a0d07]" aria-hidden>iH</span>
      </span>
      <span className="display hidden text-[26px] font-semibold leading-none tracking-tight text-brand sm:block">iHujjat</span>
    </Link>
  );
}

function SearchBar({ onOpenPalette }: { onOpenPalette: () => void }) {
  const { path, search } = useLocation();
  const [q, setQ] = useState(path === '/catalog' ? search.get('q') ?? '' : '');
  const wide = useMediaQuery('(min-width: 768px)');
  useEffect(() => { if (path !== '/catalog') setQ(''); }, [path]);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    navigate(`/catalog${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ''}`);
  };
  return (
    <form onSubmit={submit} className="relative min-w-0 flex-1" role="search">
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={wide ? 'Hujjat qidirish: ijara, oldi-sotdi, ishonchnoma…' : 'Qidirish…'}
        className="h-12 w-full rounded-full border-2 border-ink/85 bg-surface pl-5 pr-12 md:pr-24 text-[15px] text-ink placeholder:text-faint focus:border-brand focus:outline-none focus:ring-4 focus:ring-brand/35"
        aria-label="Hujjat qidirish" />
      <button type="button" onClick={onOpenPalette} className="kbd absolute right-14 top-1/2 hidden -translate-y-1/2 md:inline-flex" tabIndex={-1}>{modKey} K</button>
      <button type="submit" aria-label="Qidirish"
        className="absolute right-1.5 top-1/2 grid size-9 -translate-y-1/2 place-items-center rounded-full bg-brand text-on-brand transition-transform hover:scale-105">
        <Search className="size-[18px]" />
      </button>
    </form>
  );
}

function HeaderAction({ to, icon: Icon, label, onClick }: { to?: string; icon: typeof Archive; label: string; onClick?: () => void }) {
  const { path } = useLocation();
  const active = to && path.startsWith(to);
  const cls = cn('hidden h-11 flex-col items-center justify-center rounded-full px-3 text-[11px] font-medium transition-colors md:flex',
    active ? 'text-brand' : 'text-muted hover:bg-sunken hover:text-ink');
  const body = <><Icon className="size-5" /><span className="mt-0.5">{label}</span></>;
  return to ? <Link to={to} className={cls}>{body}</Link> : <button type="button" className={cls} onClick={onClick}>{body}</button>;
}

function MegaMenu({ open, sectionId, onClose }: { open: boolean; sectionId: string | null; onClose: () => void }) {
  const tree = useCatalogTree();
  const node = sectionId ? tree.byId.get(sectionId) : undefined;
  const media = NAVIGATION.find((g) => g.id === 'media')!;
  return (
    <AnimatePresence>
      {open && (
        <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.18 }}
          className="absolute inset-x-0 top-full z-40 border-b border-line bg-surface shadow-pop">
          <div className="mx-auto grid max-w-[1400px] gap-8 px-6 py-7 lg:grid-cols-[260px_1fr]">
            {sectionId === 'media' ? (
              <>
                <div className="rounded-3xl bg-media-soft p-5">
                  <Clapperboard className="size-8 text-media" />
                  <p className="display mt-3 text-2xl font-semibold">FinCo media</p>
                  <p className="mt-1 text-sm text-muted">Video kurs, teleprompter va soliq simulyatori</p>
                </div>
                <div className="grid content-start gap-1 sm:grid-cols-2 lg:grid-cols-3">
                  {media.items.map((it) => (
                    <Link key={it.to} to={it.to} onClick={onClose} className="flex items-center gap-3 rounded-2xl px-3 py-3 hover:bg-sunken">
                      <span className="grid size-10 place-items-center rounded-full bg-media-soft text-media"><it.icon className="size-5" /></span>
                      <span className="text-sm font-medium">{it.label}</span>
                    </Link>
                  ))}
                </div>
              </>
            ) : node ? (
              <>
                <Link to={`/catalog?node=${node.id}`} onClick={onClose} style={sectionStyle(node.id)}
                  className="group relative overflow-hidden rounded-3xl bg-[var(--sec)] p-5 text-[var(--sec-ink)]">
                  {(() => { const I = SECTION_VISUAL[node.id]?.icon ?? LayoutGrid; return <I className="size-8" />; })()}
                  <p className="display mt-3 text-2xl font-semibold">{node.title}</p>
                  <p className="mt-1 text-sm opacity-80">{node.count} ta shablon · barchasini ko‘rish →</p>
                  <div className="absolute -bottom-8 -right-8 size-32 rounded-full bg-white/25 transition-transform duration-500 group-hover:scale-125" />
                </Link>
                <div className="grid content-start gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-3">
                  {node.children.map((cid) => {
                    const c = tree.byId.get(cid);
                    return c && (
                      <div key={cid} className="py-1">
                        <Link to={`/catalog?node=${cid}`} onClick={onClose} className="flex items-baseline justify-between gap-3 rounded-xl px-3 py-2 text-sm font-semibold hover:bg-sunken">
                          <span>{c.title}</span><span className="text-xs font-normal text-faint">{c.count}</span>
                        </Link>
                        {c.children.slice(0, 5).map((gid) => {
                          const g = tree.byId.get(gid);
                          return g && <Link key={gid} to={`/catalog?node=${gid}`} onClick={onClose} className="block truncate rounded-lg px-3 py-1 text-[13px] text-muted hover:text-brand">{g.title}</Link>;
                        })}
                      </div>
                    );
                  })}
                </div>
              </>
            ) : null}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function CategoryBar() {
  const tree = useCatalogTree();
  const { path, search } = useLocation();
  const [open, setOpen] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const current = path === '/catalog' ? (search.get('node') ?? '').split('.')[0] : path.startsWith('/media') ? 'media' : '';
  const query = search.toString();
  useEffect(() => setOpen(null), [path, query]);
  const enter = (id: string) => { clearTimeout(timer.current); timer.current = setTimeout(() => setOpen(id), 120); };
  const leave = () => { clearTimeout(timer.current); timer.current = setTimeout(() => setOpen(null), 160); };
  const roots = tree.data?.roots ?? [];

  return (
    <div className="relative hidden lg:block" onMouseLeave={leave}>
      <nav className="mx-auto flex max-w-[1400px] items-center gap-1 px-6" aria-label="Bo‘limlar">
        <Link to="/catalog" className={cn('flex h-11 items-center gap-1.5 rounded-full px-3 text-sm font-medium hover:bg-sunken', path === '/catalog' && !current && 'text-brand')}>
          <LayoutGrid className="size-4" />Barchasi
        </Link>
        {roots.map((id) => {
          const n = tree.byId.get(id);
          return n && (
            <button key={id} type="button" onMouseEnter={() => enter(id)} onFocus={() => setOpen(id)} onClick={() => navigate(`/catalog?node=${id}`)}
              aria-expanded={open === id}
              className={cn('relative flex h-11 items-center gap-1 rounded-full px-3 text-sm transition-colors hover:bg-sunken',
                (current === id || open === id) ? 'font-semibold text-ink' : 'text-muted')}>
              {SECTION_VISUAL[id]?.label ?? n.title}
              <ChevronDown className={cn('size-3.5 opacity-50 transition-transform', open === id && 'rotate-180')} />
              {current === id && <motion.span layoutId="cat-underline" className="absolute inset-x-3 -bottom-px h-[3px] rounded-full bg-brand" />}
            </button>
          );
        })}
        <span className="mx-2 h-5 w-px bg-line" />
        <button type="button" onMouseEnter={() => enter('media')} onFocus={() => setOpen('media')} onClick={() => navigate('/media/course')}
          className={cn('relative flex h-11 items-center gap-1.5 rounded-full px-3 text-sm hover:bg-sunken', current === 'media' ? 'font-semibold text-media' : 'text-muted')}>
          <Clapperboard className="size-4 text-media" />FinCo media <ChevronDown className="size-3.5 opacity-50" />
          {current === 'media' && <motion.span layoutId="cat-underline" className="absolute inset-x-3 -bottom-px h-[3px] rounded-full bg-media" />}
        </button>
      </nav>
      <div onMouseEnter={() => clearTimeout(timer.current)}>
        <MegaMenu open={!!open} sectionId={open} onClose={() => setOpen(null)} />
      </div>
    </div>
  );
}

function MobileDrawer({ open, onClose, onTopup }: { open: boolean; onClose: () => void; onTopup: () => void }) {
  const tree = useCatalogTree();
  const { me } = useSession();
  const access = { loggedIn: !!me, admin: !!me?.permissions?.admin };
  return (
    <AnimatePresence>
      {open && (
        // Yopilish animatsiyasi paytida overlay bosishlarni ushlamasin (pastki menyu darhol ishlaydi)
        <motion.div className="fixed inset-0 z-50 lg:hidden" exit={{ pointerEvents: 'none' }}>
          <motion.div className="absolute inset-0 bg-black/45" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
          <motion.aside initial={{ x: '-100%' }} animate={{ x: 0 }} exit={{ x: '-100%' }} transition={{ type: 'spring', stiffness: 320, damping: 34 }}
            className="absolute inset-y-0 left-0 flex w-[86%] max-w-sm flex-col overflow-y-auto bg-surface p-5">
            <div className="mb-5 flex items-center justify-between"><Logo /><IconButton icon={X} label="Yopish" onClick={onClose} /></div>
            <p className="eyebrow mb-2">Bo‘limlar</p>
            <div className="grid grid-cols-2 gap-2">
              {(tree.data?.roots ?? []).map((id) => {
                const I = SECTION_VISUAL[id]?.icon ?? LayoutGrid;
                return (
                  <Link key={id} to={`/catalog?node=${id}`} onClick={onClose} style={sectionStyle(id)}
                    className="rounded-2xl bg-[var(--sec)] p-3 text-[var(--sec-ink)]">
                    <I className="size-5" /><span className="mt-2 block text-sm font-semibold">{SECTION_VISUAL[id]?.label}</span>
                  </Link>
                );
              })}
            </div>
            {NAVIGATION.map((g) => (
              <div key={g.id} className="mt-6">
                <p className="eyebrow mb-1">{g.title}</p>
                {g.items.filter((it) => canSee(it, access)).map((it) => (
                  <Link key={it.to} to={it.to} onClick={onClose} className="flex items-center gap-3 rounded-xl px-2 py-2.5 text-sm hover:bg-sunken">
                    <it.icon className={cn('size-5', g.id === 'media' ? 'text-media' : 'text-brand')} />{it.label}
                  </Link>
                ))}
              </div>
            ))}
            <button type="button" onClick={() => { onClose(); onTopup(); }} className="mt-6 rounded-2xl bg-coin-soft p-4 text-left text-coin">
              <Coins className="size-5" /><span className="mt-1 block text-sm font-semibold">Hisobni to‘ldirish</span>
            </button>
          </motion.aside>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function Footer() {
  const tree = useCatalogTree();
  const { me } = useSession();
  const access = { loggedIn: !!me, admin: !!me?.permissions?.admin };
  const media = NAVIGATION.find((g) => g.id === 'media')!;
  return (
    <footer className="mt-20">
      <div className="bg-deep-soft">
        <div className="mx-auto flex max-w-[1400px] flex-col items-center gap-3 px-6 py-8 text-center sm:flex-row sm:justify-between sm:text-left">
          <p className="display text-xl font-semibold text-deep">Rekvizitlarni bir marta saqlang — har bir shartnomada bir bosishda.</p>
          <Link to="/companies" className="rounded-full bg-deep px-5 py-2.5 text-sm font-semibold text-white hover:opacity-90 dark:text-[#0d1f1e]">Firmalarim</Link>
        </div>
      </div>
      <div className="bg-[#14324a] text-white/85 dark:bg-[#0e1a24]">
        <div className="mx-auto grid max-w-[1400px] gap-10 px-6 py-12 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="display text-3xl font-semibold text-white">iHujjat</p>
            <p className="mt-3 max-w-xs text-sm text-white/65">O‘zbekiston qonunchiligi asosidagi {formatNumber(tree.data?.total ?? 670)} ta rasmiy shablon. To‘ldiring, ko‘ring, Word oling.</p>
          </div>
          <div>
            <p className="mb-3 text-sm font-semibold text-white">Hujjatlar</p>
            {(tree.data?.roots ?? []).map((id) => <Link key={id} to={`/catalog?node=${id}`} className="block py-1 text-sm hover:text-white hover:underline">{tree.byId.get(id)?.title}</Link>)}
          </div>
          <div>
            <p className="mb-3 text-sm font-semibold text-white">Kabinet</p>
            {NAVIGATION[0].items.filter((it) => canSee(it, access)).map((it) => <Link key={it.to} to={it.to} className="block py-1 text-sm hover:text-white hover:underline">{it.label}</Link>)}
          </div>
          <div>
            <p className="mb-3 text-sm font-semibold text-white">FinCo media</p>
            {media.items.map((it) => <Link key={it.to} to={it.to} className="block py-1 text-sm hover:text-white hover:underline">{it.label}</Link>)}
          </div>
        </div>
        <div className="border-t border-white/10">
          <div className="mx-auto flex max-w-[1400px] flex-wrap justify-between gap-2 px-6 py-4 text-xs text-white/75">
            <span>© {new Date().getFullYear()} iHujjat · manba: yurxizmat.uz</span>
            <span className="flex flex-wrap gap-x-4 gap-y-1">
              <button type="button" onClick={() => openLegal('privacy')} className="min-h-6 hover:text-white hover:underline">Maxfiylik siyosati</button>
              <button type="button" onClick={() => openLegal('terms')} className="min-h-6 hover:text-white hover:underline">Foydalanish shartlari</button>
              <span>Hujjatlar ma’lumot uchun; muhim bitimlarda yurist bilan maslahatlashing.</span>
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}

export function AppShell({ children, theme, onToggleTheme, onOpenPalette }: {
  children: ReactNode; theme: 'light' | 'dark'; onToggleTheme: () => void; onOpenPalette: () => void;
}) {
  const [drawer, setDrawer] = useState(false);
  const [topup, setTopup] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { path } = useLocation();
  const { me } = useSession();
  useEffect(() => setDrawer(false), [path]);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 8);
    on();
    window.addEventListener('scroll', on, { passive: true });
    return () => window.removeEventListener('scroll', on);
  }, []);
  const mobile = [
    { to: '/', label: 'Asosiy', icon: LayoutGrid },
    { to: '/catalog', label: 'Katalog', icon: Search },
    { to: '/archive', label: 'Hujjatlar', icon: Archive },
    // Ichki FinCo media o‘rniga — har bir foydalanuvchiga kerakli bo‘lim
    { to: '/companies', label: 'Firmalar', icon: Building2 },
  ];

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="sr-only z-[70] rounded-full bg-ink px-4 py-2 text-sm font-semibold text-canvas focus:not-sr-only focus:fixed focus:left-4 focus:top-4">
        Asosiy mazmunga o‘tish
      </a>
      <header className={cn('sticky top-0 z-40 border-b bg-surface/95 backdrop-blur-md transition-shadow', scrolled ? 'border-line shadow-card' : 'border-transparent')}>
        <div className="mx-auto flex h-[76px] max-w-[1400px] items-center gap-3 px-4 sm:gap-5 sm:px-6">
          <IconButton icon={Menu} label="Menyu" className="lg:hidden" onClick={() => setDrawer(true)} />
          <Logo />
          <SearchBar onOpenPalette={onOpenPalette} />
          <div className="flex items-center gap-0.5">
            <HeaderAction to="/companies" icon={Building2} label="Firmalar" />
            <HeaderAction to="/archive" icon={Archive} label="Hujjatlarim" />
            {me && (
              <button type="button" onClick={() => (me.demo_topup ? setTopup(true) : navigate('/wallet'))}
                className="hidden h-10 items-center gap-1.5 rounded-full bg-coin-soft px-3.5 text-sm font-semibold tabular-nums text-coin transition-transform hover:scale-[1.03] sm:flex">
                <Coins className="size-4" />{formatNumber(me.wallet.balance)}
              </button>
            )}
            <IconButton icon={theme === 'dark' ? Sun : Moon} label={theme === 'dark' ? 'Yorug‘ mavzu' : 'Qorong‘i mavzu'} onClick={onToggleTheme} />
            <UserMenu />
            <button type="button" onClick={() => navigate('/catalog')}
              className="shine ml-1 hidden h-11 items-center gap-1.5 rounded-full bg-ink px-5 text-sm font-semibold text-canvas transition-transform hover:-translate-y-px xl:flex">
              <Plus className="size-4" />Yangi hujjat
            </button>
          </div>
        </div>
        <CategoryBar />
        {me && !me.consent && me.auth === 'telegram' && (
          <div className="bg-danger text-canvas">
            <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-center gap-x-3 gap-y-1 px-4 py-2 text-center text-xs font-medium sm:text-sm">
              <ShieldAlert className="size-4" />Maxfiylik roziligi faol emas: yangi hujjat va ma’lumot saqlash to‘xtatilgan.
              {me.bot && <a href={botLink(me.bot)} target="_blank" rel="noreferrer" className="rounded-full bg-canvas/20 px-3 py-0.5 font-semibold hover:bg-canvas/30">Botda rozilik berish</a>}
            </div>
          </div>
        )}
      </header>

      <MobileDrawer open={drawer} onClose={() => setDrawer(false)} onTopup={() => (me ? (me.demo_topup ? setTopup(true) : navigate('/wallet')) : openLogin())} />
      <main id="main" tabIndex={-1} className="min-h-[calc(100dvh-var(--header-h))] flex-1 pb-24 outline-none lg:pb-0">{children}</main>
      <Footer />

      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-line bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden" aria-label="Tezkor menyu">
        {mobile.map((it) => {
          const active = it.to === '/' ? path === '/' : path.startsWith(it.to) || (it.to === '/catalog' && path.startsWith('/studio'));
          return (
            <Link key={it.to} to={it.to} className={cn('relative flex flex-col items-center gap-0.5 py-2.5 text-[11px] font-medium', active ? 'text-brand' : 'text-faint')}>
              {active && <motion.span layoutId="mob-dot" className="absolute top-0 h-[3px] w-8 rounded-full bg-brand" />}
              <it.icon className="size-5" />{it.label}
            </Link>
          );
        })}
      </nav>
      {me && <TopupModal open={topup} onClose={() => setTopup(false)} />}
    </div>
  );
}

/** Sahifa ichidagi standart konteyner. */
export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn('mx-auto w-full max-w-[1400px] px-4 sm:px-6', className)}>{children}</div>;
}
