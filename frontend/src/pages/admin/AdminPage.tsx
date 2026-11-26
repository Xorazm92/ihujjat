/**
 * Boshqaruv paneli (bot: 🛠 Admin paneli + 👑 Owner paneli).
 * Bo‘limlar huquqqa qarab ko‘rinadi; har bir amal serverda qayta tekshiriladi.
 */
import { motion } from '@/shared/ui/motion';
import {
  Archive, BarChart3, Coins, FileStack, FileUp, Gauge, Inbox, KeyRound, type LucideIcon, Megaphone, RefreshCw, ShieldCheck,
  TrendingUp, UserCog, Users,
} from 'lucide-react';
import { useOverview, type Overview } from '@/entities/admin';
import { useSession } from '@/entities/user';
import { RequireLogin } from '@/features/auth';
import { useSearchParam } from '@/shared/lib/router';
import { cn, formatNumber } from '@/shared/lib/utils';
import { Badge, EmptyState, ErrorState, IconButton, PageHeader, Skeleton, Stat } from '@/shared/ui/primitives';
import { AdminsPanel, ArchivePanel, BroadcastPanel, PrivacyPanel, SpecialPanel, TemplatesPanel, UsersPanel } from './panels';

type TabId = 'overview' | 'users' | 'templates' | 'broadcast' | 'special' | 'admins' | 'archive' | 'privacy';
interface Tab { id: TabId; label: string; icon: LucideIcon; allowed: (p: Overview['permissions']) => boolean; badge?: (o: Overview) => number }

const TABS: Tab[] = [
  { id: 'overview', label: 'Umumiy', icon: Gauge, allowed: (p) => p.admin },
  { id: 'users', label: 'Foydalanuvchilar', icon: Users, allowed: (p) => p.owner || p.credit },
  { id: 'templates', label: 'Shablonlar', icon: FileUp, allowed: (p) => p.admin },
  { id: 'broadcast', label: 'Ommaviy xabar', icon: Megaphone, allowed: (p) => p.broadcast, badge: (o) => o.pending.broadcast },
  { id: 'special', label: 'Maxsus kirishlar', icon: KeyRound, allowed: (p) => p.special, badge: (o) => o.pending.special },
  { id: 'admins', label: 'Adminlar', icon: UserCog, allowed: (p) => p.owner },
  { id: 'archive', label: 'Arxiv kanali', icon: Archive, allowed: (p) => p.owner, badge: (o) => o.pending.archive },
  { id: 'privacy', label: 'Maxfiylik', icon: Inbox, allowed: (p) => p.owner, badge: (o) => o.pending.privacy },
];

export function AdminPage() {
  return (
    <RequireLogin title="Boshqaruv paneli" text="Owner va adminlar uchun. Telegram orqali kiring.">
      <AdminInner />
    </RequireLogin>
  );
}

function AdminInner() {
  const { me } = useSession();
  const { data, error, refetch, loading } = useOverview();
  const [tabParam, setTab] = useSearchParam('tab', 'overview');

  if (me && !me.permissions.admin) {
    return <EmptyState level="h1" icon={ShieldCheck} title="Bu bo‘lim admin va owner uchun" text="Admin huquqi owner tomonidan beriladi. Telegram ID’ingizni ownerga yuboring." />;
  }
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <div className="space-y-4"><Skeleton className="h-16 rounded-2xl" /><Skeleton className="h-96 rounded-3xl" /></div>;

  const tabs = TABS.filter((t) => t.allowed(data.permissions));
  const tab = tabs.find((t) => t.id === tabParam) ?? tabs[0];

  return (
    <>
      <PageHeader eyebrow={data.permissions.owner ? 'Owner paneli' : 'Admin paneli'} title="Boshqaruv"
        description="Bot va sayt uchun yagona boshqaruv: shablonlar, foydalanuvchilar, balans, xabarlar va ruxsatlar."
        actions={<IconButton icon={RefreshCw} label="Yangilash" onClick={() => refetch()} className={cn(loading && 'animate-spin')} />} />
      <div className="no-scrollbar -mx-4 mb-6 flex gap-1.5 overflow-x-auto px-4 sm:mx-0 sm:px-0" role="tablist">
        {tabs.map((t) => {
          const count = t.badge?.(data) ?? 0;
          const active = t.id === tab.id;
          return (
            <button key={t.id} type="button" role="tab" aria-selected={active} onClick={() => setTab(t.id === 'overview' ? '' : t.id)}
              className={cn('relative flex shrink-0 items-center gap-2 rounded-full px-4 py-2.5 text-sm font-medium transition-colors',
                active ? 'text-canvas' : 'text-muted hover:bg-sunken hover:text-ink')}>
              {active && <motion.span layoutId="admin-tab" className="absolute inset-0 rounded-full bg-ink" transition={{ type: 'spring', stiffness: 400, damping: 34 }} />}
              <t.icon className="relative size-4" /><span className="relative">{t.label}</span>
              {count > 0 && <span className="relative grid h-5 min-w-5 place-items-center rounded-full bg-brand px-1.5 text-[11px] font-bold text-on-brand">{count}</span>}
            </button>
          );
        })}
      </div>
      <motion.div key={tab.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }}>
        {tab.id === 'overview' && <OverviewPanel data={data} onTab={setTab} />}
        {tab.id === 'users' && <UsersPanel canCredit={data.permissions.credit} />}
        {tab.id === 'templates' && <TemplatesPanel />}
        {tab.id === 'broadcast' && <BroadcastPanel />}
        {tab.id === 'special' && <SpecialPanel />}
        {tab.id === 'admins' && <AdminsPanel />}
        {tab.id === 'archive' && <ArchivePanel />}
        {tab.id === 'privacy' && <PrivacyPanel />}
      </motion.div>
    </>
  );
}

function OverviewPanel({ data, onTab }: { data: Overview; onTab: (t: string) => void }) {
  const s = data.stats;
  const days = lastDays(14, data.daily);
  const max = Math.max(1, ...days.map((d) => d.count));
  const pend = [
    { key: 'special', label: 'Maxsus kirish so‘rovlari', count: data.pending.special, tab: 'special', ok: data.permissions.special },
    { key: 'privacy', label: 'Maxfiylik murojaatlari', count: data.pending.privacy, tab: 'privacy', ok: data.permissions.owner },
    { key: 'archive', label: 'Kanalga yuklanmagan hujjatlar', count: data.pending.archive, tab: 'archive', ok: data.permissions.owner },
    { key: 'broadcast', label: 'Navbatdagi xabarlar', count: data.pending.broadcast, tab: 'broadcast', ok: data.permissions.broadcast },
  ].filter((p) => p.ok);
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Foydalanuvchilar" value={formatNumber(s.users)} hint={`${formatNumber(s.web_sessions)} tasi saytga kirgan`} icon={Users} tone="brand" />
        <Stat label="Hujjatlar" value={formatNumber(s.documents)} hint={`so‘nggi 7 kunda +${formatNumber(s.documents_week)}`} icon={FileStack} tone="deep" />
        <Stat label="Daromad (pullik Word)" value={formatNumber(s.revenue)} hint={`to‘ldirilgan: ${formatNumber(s.topups)} Ucoin`} icon={Coins} tone="coin" />
        <Stat label="Saqlangan firmalar" value={formatNumber(s.companies)} hint={`${formatNumber(s.profiles)} ta profil · ${s.admins} admin`} icon={BarChart3} tone="media" />
      </div>
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <section className="card p-6">
          <div className="flex items-center justify-between">
            <p className="display flex items-center gap-2 text-lg font-semibold"><TrendingUp className="size-4 text-faint" />Hujjatlar · 14 kun</p>
            <span className="text-xs text-faint">jami {formatNumber(days.reduce((a, d) => a + d.count, 0))}</span>
          </div>
          <div className="mt-6 flex h-44 items-end gap-1.5" role="img" aria-label="Kunlik hujjatlar diagrammasi">
            {days.map((d, i) => (
              <div key={d.date} className="group relative flex h-full flex-1 flex-col justify-end">
                <motion.div initial={{ height: 0 }} animate={{ height: `${(d.count / max) * 100}%` }} transition={{ delay: i * 0.025, type: 'spring', stiffness: 120, damping: 18 }}
                  className={cn('min-h-[3px] rounded-t-md', i === days.length - 1 ? 'bg-brand' : 'bg-deep/70 group-hover:bg-deep')} />
                <span className="pointer-events-none absolute -top-7 left-1/2 hidden -translate-x-1/2 whitespace-nowrap rounded-md bg-ink px-1.5 py-0.5 text-[11px] font-semibold text-canvas group-hover:block">{d.count}</span>
              </div>
            ))}
          </div>
          <div className="mt-2 flex justify-between text-[11px] text-faint"><span>{fmtDay(days[0].date)}</span><span>Bugun</span></div>
        </section>
        <section className="card p-6">
          <p className="display text-lg font-semibold">Kutilayotgan ishlar</p>
          <ul className="mt-3 space-y-2">
            {pend.map((p) => (
              <li key={p.key}>
                <button type="button" onClick={() => onTab(p.tab)} className="flex w-full items-center justify-between rounded-2xl bg-sunken px-4 py-3 text-left text-sm transition-colors hover:bg-line">
                  <span>{p.label}</span>
                  <Badge tone={p.count ? 'brand' : 'ok'}>{p.count || '✓'}</Badge>
                </button>
              </li>
            ))}
          </ul>
          <div className="mt-5 rounded-2xl border border-line p-4 text-sm">
            <p className="font-medium">Arxiv kanali</p>
            <p className="mt-0.5 text-xs text-muted">{data.channel ? `${data.channel.title} · ${data.channel.id}` : 'Ulanmagan — hujjat nusxalari kanalga yuborilmaydi.'}</p>
            {!data.telegram && <p className="mt-1 text-xs text-danger">Telegram bot tokeni sozlanmagan.</p>}
          </div>
        </section>
      </div>
      <section className="card p-6">
        <p className="display text-lg font-semibold">Eng ko‘p yaratilgan hujjatlar</p>
        {!data.top.length ? <p className="mt-2 text-sm text-muted">Hali hujjat yaratilmagan.</p> : (
          <ol className="mt-4 space-y-3">
            {data.top.map((t, i) => (
              <li key={i} className="flex items-center gap-3">
                <span className="display w-6 text-lg font-semibold text-faint">{i + 1}</span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{t.title}</p>
                  <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-sunken">
                    <motion.div initial={{ width: 0 }} animate={{ width: `${(t.count / data.top[0].count) * 100}%` }} className="h-full rounded-full bg-brand" />
                  </div>
                </div>
                <span className="text-sm font-semibold tabular-nums">{formatNumber(t.count)}</span>
              </li>
            ))}
          </ol>
        )}
        <p className="mt-5 text-xs text-faint">Katalogda {formatNumber(s.catalog_total)} ta hujjat, shundan {s.custom_templates} tasi admin yuklagan.</p>
      </section>
    </div>
  );
}

function lastDays(n: number, rows: { date: string; count: number }[]) {
  const map = new Map(rows.map((r) => [r.date, r.count]));
  const out: { date: string; count: number }[] = [];
  const now = new Date(Date.now() + 5 * 3600_000); // Toshkent vaqti (UTC+5)
  for (let i = n - 1; i >= 0; i--) {
    const d = new Date(now.getTime() - i * 86_400_000).toISOString().slice(0, 10);
    out.push({ date: d, count: map.get(d) ?? 0 });
  }
  return out;
}

const fmtDay = (iso: string) => `${iso.slice(8, 10)}.${iso.slice(5, 7)}`;
