/** Maxsus bo‘lim (bot: 🔐 Maxsus bo‘lim): ruxsat berilgan hamkorlar uchun bepul buxgalteriya shartnomalari. */
import { motion } from '@/shared/ui/motion';
import { ArrowRight, CalendarClock, Clock3, FileSignature, KeyRound, LockKeyhole, RotateCcw, Send, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { accountApi, useSpecial } from '@/entities/account';
import { RequireLogin } from '@/features/auth';
import { setQueryData } from '@/shared/api/query';
import { Link } from '@/shared/lib/router';
import { useOverlay } from '@/shared/ui/overlay';
import { Badge, Button, ErrorState, PageHeader, Skeleton } from '@/shared/ui/primitives';

export function SpecialPage() {
  return (
    <RequireLogin title="Maxsus bo‘lim" text="Hamkorlar uchun bepul shartnomalar. Avval Telegram orqali kiring.">
      <SpecialInner />
    </RequireLogin>
  );
}

const ICONS: Record<string, typeof CalendarClock> = { sp_r: CalendarClock, sp_o: RotateCcw };
const TEXT: Record<string, string> = {
  sp_r: 'Oylik buxgalteriya xizmati: tarif, oylik summa va muddat. Ijrochi firmani ro‘yxatdan tanlaysiz.',
  sp_o: 'Buxgalteriya hisobini qayta tiklash: tiklanadigan davr, ish muddati va umumiy summa.',
};

function SpecialInner() {
  const { data, error, refetch } = useSpecial();
  const { toast } = useOverlay();
  const [busy, setBusy] = useState(false);

  const request = async () => {
    setBusy(true);
    try {
      setQueryData('special', await accountApi.requestSpecial());
      toast({ tone: 'ok', title: 'So‘rov yuborildi', text: 'Owner yoki vakolatli admin tasdiqlagach bo‘lim ochiladi.' });
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    } finally {
      setBusy(false);
    }
  };

  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <Skeleton className="h-80 rounded-3xl" />;

  return (
    <>
      <PageHeader eyebrow="Hamkorlar uchun" title="Maxsus bo‘lim"
        description="Ruxsat berilgan foydalanuvchilar uchun bepul shartnomalar: yagona raqamlash va to‘liq Word matn bilan."
        actions={data.allowed ? <Badge tone="ok"><ShieldCheck className="size-3" />Ruxsat berilgan · {data.documents} ta hujjat</Badge> : undefined} />
      {data.allowed ? (
        <div className="grid gap-5 md:grid-cols-2">
          {data.templates.map((t, i) => {
            const Icon = ICONS[t.id] ?? FileSignature;
            return (
              <motion.div key={t.id} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}>
                <Link to={`/studio/${t.id}`} className="group card relative block overflow-hidden p-6 transition-all hover:-translate-y-1 hover:shadow-lift">
                  <div aria-hidden className="absolute -right-12 -top-12 size-40 rounded-full bg-deep-soft transition-transform duration-500 group-hover:scale-125" />
                  <div className="relative">
                    <span className="grid size-12 place-items-center rounded-2xl bg-deep text-white dark:text-[#0d1f1e]"><Icon className="size-6" /></span>
                    <Badge tone="deep" className="mt-4">{t.kind}</Badge>
                    <p className="display mt-2 text-2xl font-semibold leading-tight">{t.title}</p>
                    <p className="mt-2 text-sm text-muted">{TEXT[t.id]}</p>
                    <div className="mt-5 flex items-center justify-between">
                      <Badge tone="ok">Bepul</Badge>
                      <span className="flex items-center gap-1 text-sm font-semibold text-brand">To‘ldirish<ArrowRight className="size-4 transition-transform group-hover:translate-x-1" /></span>
                    </div>
                  </div>
                </Link>
              </motion.div>
            );
          })}
        </div>
      ) : (
        <div className="card relative mx-auto max-w-2xl overflow-hidden p-8 text-center sm:p-10">
          <div aria-hidden className="absolute inset-x-0 -top-24 mx-auto size-64 rounded-full bg-deep-soft" />
          <div className="relative">
            <span className="mx-auto grid size-16 place-items-center rounded-3xl bg-deep text-white dark:text-[#0d1f1e]">
              {data.state === 'pending' ? <Clock3 className="size-8" /> : <LockKeyhole className="size-8" />}
            </span>
            <p className="display mt-5 text-3xl font-semibold">
              {data.state === 'pending' ? 'So‘rovingiz ko‘rib chiqilmoqda' : 'Kirish uchun ruxsat kerak'}
            </p>
            <p className="mx-auto mt-2 max-w-md text-sm text-muted">
              {data.state === 'pending' ? 'Owner yoki maxsus kirishlarni tasdiqlovchi admin so‘rovni ko‘rib chiqadi. Tasdiqlangach shu sahifa ochiladi.'
                : data.state === 'rejected' || data.state === 'revoked' ? 'Avvalgi ruxsat yopilgan. Zarur bo‘lsa, qayta so‘rov yuboring.'
                  : 'Bu bo‘lim hamkor buxgalteriya firmalari uchun. So‘rov yuboring — tasdiqlangach shartnomalar bepul yaratiladi.'}
            </p>
            {data.state !== 'pending' && (
              <Button variant="primary" size="lg" icon={Send} loading={busy} onClick={request} className="mt-6">Kirish uchun so‘rov yuborish</Button>
            )}
            <div className="mt-8 grid gap-3 text-left sm:grid-cols-3">
              {[[KeyRound, 'So‘rov', 'Bir bosishda yuboriladi'], [ShieldCheck, 'Tasdiq', 'Owner yoki vakolatli admin'], [FileSignature, 'Shartnoma', 'Bepul, yagona raqam bilan']].map(([I, a, b]) => {
                const Icon = I as typeof KeyRound;
                return (
                  <div key={a as string} className="rounded-2xl bg-sunken p-4">
                    <Icon className="size-5 text-deep" /><p className="mt-2 text-sm font-semibold">{a as string}</p><p className="text-xs text-muted">{b as string}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
