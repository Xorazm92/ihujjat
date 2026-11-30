import { RequireLogin } from '@/features/auth';
import { ArrowDownLeft, ArrowUpRight, Coins, Gift, Wallet as WalletIcon } from 'lucide-react';
import { useState } from 'react';
import { LEDGER_LABELS, useWalletInfo } from '@/entities/wallet';
import { TopupModal } from '@/features/wallet-topup';
import { cn, formatDate, formatNumber } from '@/shared/lib/utils';
import { Button, EmptyState, ErrorState, PageHeader, SectionTitle, Skeleton, Stat } from '@/shared/ui/primitives';
import { FREE_DOCUMENTS } from '@/shared/lib/pricing';

export function WalletPage() {
  return (
    <RequireLogin title="Ucoin hisobingiz" text={`Kiring — ${FREE_DOCUMENTS} ta hujjat bepul. Balans bot bilan umumiy.`}>
      <WalletPageInner />
    </RequireLogin>
  );
}

function WalletPageInner() {
  const { data, loading, error, refetch } = useWalletInfo();
  const [open, setOpen] = useState(false);
  const w = data?.wallet;
  return (
    <>
      <PageHeader eyebrow="iHujjat" title="Hisobim"
        description={`Dastlabki ${w?.free_total ?? FREE_DOCUMENTS} ta hujjat bepul. Keyin har bir yangi Word hujjat ${formatNumber(w?.price ?? 1000)} Ucoin. Arxivdan qayta yuklash bepul.`}
        actions={<Button variant="coin" icon={Coins} onClick={() => setOpen(true)}>Hisobni to‘ldirish</Button>} />
      {error ? <ErrorState error={error} onRetry={refetch} /> : loading || !w ? (
        <div className="grid gap-3 sm:grid-cols-3">{Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className="h-28 rounded-2xl" />)}</div>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <Stat label="Balans" value={formatNumber(w.balance)} hint="Ucoin" icon={Coins} tone="coin" />
            <Stat label="Bepul hujjatlar" value={w.free_left} hint={`${w.free_total ?? FREE_DOCUMENTS} tadan`} icon={Gift} tone="ok" />
            <Stat label="Keyingi hujjat narxi" value={w.next_cost ? formatNumber(w.next_cost) : 'Bepul'} hint={w.next_cost ? 'Ucoin' : 'bepul limitdan'} icon={WalletIcon} tone="brand" />
          </div>
          <div className="mt-8">
            <SectionTitle>Amallar tarixi</SectionTitle>
            {!data.ledger.length ? <EmptyState icon={WalletIcon} title="Hali amal yo‘q" /> : (
              <ul className="card divide-y divide-line">
                {data.ledger.map((e, i) => {
                  const plus = e.amount > 0;
                  return (
                    <li key={i} className="flex items-center gap-3 px-4 py-3">
                      <span className={cn('grid size-9 place-items-center rounded-xl', plus ? 'bg-ok-soft text-ok' : 'bg-sunken text-muted')}>
                        {plus ? <ArrowDownLeft className="size-4" /> : <ArrowUpRight className="size-4" />}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium">{LEDGER_LABELS[e.kind] ?? e.kind}</p>
                        <p className="truncate text-xs text-faint">{e.note} · {formatDate(e.created_at)}</p>
                      </div>
                      <span className={cn('text-sm font-semibold tabular-nums', plus ? 'text-ok' : e.amount < 0 ? 'text-ink' : 'text-faint')}>
                        {plus ? '+' : ''}{e.amount ? formatNumber(e.amount) : 'bepul'}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </>
      )}
      <TopupModal open={open} onClose={() => setOpen(false)} />
    </>
  );
}
