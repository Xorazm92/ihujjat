/** Telegram orqali kirish: havola → botda tasdiqlash → sahifa avtomatik yangilanadi. */
import { motion } from '@/shared/ui/motion';
import { CheckCircle2, ExternalLink, KeyRound, LogIn, LogOut, RefreshCw, ShieldCheck, Smartphone, User, UserRound, Wallet } from 'lucide-react';
import { type ReactNode, useCallback, useEffect, useRef, useState } from 'react';
import { authApi, initialsOf, openLogin, refreshSession, ROLE_LABELS, useSession, type LoginStart } from '@/entities/user';
import { Link } from '@/shared/lib/router';
import { cn } from '@/shared/lib/utils';
import { Modal, useOverlay } from '@/shared/ui/overlay';
import { Button, EmptyState, Spinner } from '@/shared/ui/primitives';

function TelegramIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="currentColor" aria-hidden>
      <path d="M21.9 4.3 18.7 19.4c-.2 1-.9 1.3-1.7.8l-4.8-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.9 8.9-8c.4-.3-.1-.5-.6-.2L6.5 13.2 1.8 11.7c-1-.3-1-1 .2-1.5l18.4-7.1c.9-.3 1.6.2 1.5 1.2Z" />
    </svg>
  );
}

export function LoginModal({ open, onClose, reason }: { open: boolean; onClose: () => void; reason?: string }) {
  const { toast } = useOverlay();
  const [start, setStart] = useState<LoginStart | null>(null);
  const [state, setState] = useState<'idle' | 'loading' | 'waiting' | 'expired' | 'error'>('idle');
  const [error, setError] = useState('');
  const timer = useRef<ReturnType<typeof setInterval>>(undefined);

  const begin = useCallback(async () => {
    setState('loading');
    setError('');
    try {
      const s = await authApi.start();
      if (s.mode === 'local') { onClose(); return; }
      setStart(s);
      setState('waiting');
    } catch (e) {
      setError((e as Error).message);
      setState('error');
    }
  }, [onClose]);

  useEffect(() => {
    if (open) begin();
    else { setStart(null); setState('idle'); }
  }, [open, begin]);

  useEffect(() => {
    clearInterval(timer.current);
    if (state !== 'waiting' || !start) return;
    const deadline = Date.now() + start.expires_in * 1000;
    timer.current = setInterval(async () => {
      if (Date.now() > deadline) { setState('expired'); return; }
      try {
        const r = await authApi.poll(start.nonce);
        if (r.state === 'confirmed') {
          clearInterval(timer.current);
          refreshSession();
          toast({ tone: 'ok', title: `Xush kelibsiz, ${r.user?.name ?? ''}!`, text: 'Botdagi hisobingiz, firmalar va hujjatlar ulandi.' });
          onClose();
        } else if (r.state === 'expired') setState('expired');
      } catch { /* tarmoq uzilishi — keyingi urinish */ }
    }, 2000);
    return () => clearInterval(timer.current);
  }, [state, start, onClose, toast]);

  return (
    <Modal open={open} onClose={onClose} size="sm" title="Telegram orqali kirish"
      description={reason ?? 'Botdagi hisobingiz bilan kiring — parol kerak emas.'}>
      {state === 'loading' && <div className="grid place-items-center py-10"><Spinner /></div>}
      {state === 'error' && (
        <div className="space-y-4 text-center">
          <p className="text-sm text-danger">{error}</p>
          <Button icon={RefreshCw} onClick={begin}>Qayta urinish</Button>
        </div>
      )}
      {state === 'expired' && (
        <div className="space-y-4 py-4 text-center">
          <p className="text-sm text-muted">Havola muddati tugadi (5 daqiqa).</p>
          <Button variant="primary" icon={RefreshCw} onClick={begin}>Yangi havola</Button>
        </div>
      )}
      {state === 'waiting' && start && (
        <div className="space-y-5">
          <a href={start.link} target="_blank" rel="noreferrer"
            className="shine flex h-14 w-full items-center justify-center gap-3 rounded-full bg-[#1a7cab] text-[15px] font-semibold text-white shadow-lift transition-transform hover:-translate-y-0.5">
            <TelegramIcon className="size-6" />@{start.bot} da tasdiqlash<ExternalLink className="size-4 opacity-70" />
          </a>
          <div className="flex items-center gap-4 rounded-2xl bg-sunken p-4">
            <div className="display grid size-16 shrink-0 place-items-center rounded-2xl bg-surface text-3xl font-semibold tabular-nums shadow-card">{start.code}</div>
            <p className="text-sm text-muted">Botda <b className="text-ink">shu kod</b> ko‘rinadi. Mos bo‘lsa, <b className="text-ink">«Ha, men kiryapman»</b> tugmasini bosing.</p>
          </div>
          <ol className="space-y-2.5 text-sm">
            {[
              [Smartphone, 'Tugmani bosing — Telegram ochiladi va «Start» bosiladi'],
              [ShieldCheck, 'Botda kodni tekshirib, kirishni tasdiqlang'],
              [CheckCircle2, 'Shu sahifaga qayting — o‘zi yangilanadi'],
            ].map(([Icon, text], i) => {
              const I = Icon as typeof Smartphone;
              return <li key={i} className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-full bg-brand-soft text-brand"><I className="size-4" /></span>{text as string}</li>;
            })}
          </ol>
          <div className="flex items-center justify-center gap-2 text-xs text-faint"><Spinner className="size-3.5" />Tasdiq kutilmoqda…</div>
        </div>
      )}
    </Modal>
  );
}

/** Global kirish oynasi: `openLogin()` hodisasini tinglaydi. */
export function LoginHost() {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<string | undefined>();
  useEffect(() => {
    const on = (e: Event) => { setReason((e as CustomEvent).detail); setOpen(true); };
    window.addEventListener('ih:login', on);
    return () => window.removeEventListener('ih:login', on);
  }, []);
  return <LoginModal open={open} onClose={() => setOpen(false)} reason={reason} />;
}

export function UserMenu() {
  const { me, guest, data } = useSession();
  const [open, setOpen] = useState(false);
  const { toast } = useOverlay();
  if (guest) {
    return (
      <button type="button" onClick={() => openLogin()} aria-label="Telegram orqali kirish" className="flex h-11 items-center gap-2 rounded-full bg-[#1a7cab] px-4 text-sm font-semibold text-white transition-transform hover:-translate-y-px">
        <TelegramIcon className="size-[18px]" /><span className="hidden sm:inline">Kirish</span>
      </button>
    );
  }
  // Sessiya yuklanguncha joy band qilinadi (sarlavha o‘ng qismi siljimasin — CLS)
  if (data === undefined) return <span aria-hidden className="block h-11 w-11 sm:w-[98px]" />;
  if (!me || me.auth === 'local') return null;
  const display = me.display_name || me.name;
  const initials = initialsOf(display);
  const links = [
    { to: '/profile', label: 'Profil va maxfiylik', icon: UserRound },
    { to: '/wallet', label: 'Hisobim', icon: Wallet },
    { to: '/special', label: 'Maxsus bo‘lim', icon: KeyRound },
    ...(me.permissions?.admin ? [{ to: '/admin', label: 'Boshqaruv paneli', icon: ShieldCheck }] : []),
  ];
  return (
    <div className="relative">
      <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-label="Hisob menyusi"
        className="grid size-11 place-items-center rounded-full bg-deep text-sm font-bold text-white ring-2 ring-surface transition-transform hover:scale-105 dark:text-[#0d1f1e]">
        {initials || <User className="size-5" />}
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <motion.div initial={{ opacity: 0, y: -6, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }}
            className="absolute right-0 top-full z-50 mt-2 w-64 rounded-3xl border border-line bg-surface p-2 shadow-pop">
            <div className="px-3 py-2.5">
              <p className="truncate font-semibold">{display}</p>
              <p className="text-xs text-faint">ID {me.id} · {ROLE_LABELS[me.role ?? 'user']}</p>
            </div>
            <div className="my-1 border-t border-line" />
            {links.map((l) => (
              <Link key={l.to} to={l.to} onClick={() => setOpen(false)} className="flex items-center gap-2.5 rounded-2xl px-3 py-2.5 text-sm hover:bg-sunken">
                <l.icon className="size-4 text-faint" />{l.label}
              </Link>
            ))}
            <div className="my-1 border-t border-line" />
            <button type="button" onClick={async () => { await authApi.logout(); refreshSession(); setOpen(false); toast({ tone: 'info', title: 'Hisobdan chiqdingiz' }); }}
              className="flex w-full items-center gap-2 rounded-2xl px-3 py-2.5 text-sm text-danger hover:bg-danger-soft">
              <LogOut className="size-4" />Chiqish
            </button>
          </motion.div>
        </>
      )}
    </div>
  );
}

/** Kirish talab qiladigan sahifalar uchun to‘siq. */
export function RequireLogin({ children, title, text }: { children: ReactNode; title: string; text: string }) {
  const { guest, loading } = useSession();
  // Kirish taklifi bilan bir xil o‘lchamdagi skelet — yuklanish tugaganda mazmun siljimaydi (CLS)
  if (loading) {
    return (
      <div className="mx-auto max-w-xl py-10" aria-busy="true" aria-label="Yuklanmoqda">
        <div className="h-[316px] animate-pulse rounded-3xl bg-sunken" />
      </div>
    );
  }
  if (!guest) return <>{children}</>;
  return (
    <div className={cn('mx-auto max-w-xl py-10')}>
      <EmptyState level="h1" icon={LogIn} title={title} text={text}
        action={<Button variant="primary" size="lg" icon={LogIn} onClick={() => openLogin()}>Telegram orqali kirish</Button>} />
    </div>
  );
}
