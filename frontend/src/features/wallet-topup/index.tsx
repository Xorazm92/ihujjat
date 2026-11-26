import { Coins } from 'lucide-react';
import { useState } from 'react';
import { useWalletInfo, walletApi } from '@/entities/wallet';
import { useSession } from '@/entities/user';
import { invalidate, useMutation } from '@/shared/api/query';
import { cn, formatCoin, formatNumber } from '@/shared/lib/utils';
import { Modal, useOverlay } from '@/shared/ui/overlay';
import { Button } from '@/shared/ui/primitives';

export function TopupModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { data } = useWalletInfo(open);
  const { toast } = useOverlay();
  const [amount, setAmount] = useState(10000);
  const topup = useMutation(walletApi.topup);
  const wallet = data?.wallet;
  const { me } = useSession();

  const submit = async () => {
    try {
      const res = await topup.run(amount);
      invalidate('wallet', 'me');
      toast({ tone: 'ok', title: res.message });
      onClose();
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    }
  };

  return (
    <Modal open={open} onClose={onClose} size="sm" title="Hisobni to‘ldirish"
      description={data?.demo_topup ? 'Test rejimi (faqat egasi uchun): summa darhol qo‘shiladi.' : 'To‘lov Telegram botdagi «💳 Hisobim» bo‘limi orqali. Balans sayt bilan umumiy.'}
      footer={<>
        <Button onClick={onClose}>Yopish</Button>
        {data?.demo_topup && <Button variant="coin" icon={Coins} loading={topup.pending} onClick={submit}>+{formatNumber(amount)} Ucoin</Button>}
        {data && !data.demo_topup && data.bot && (
          <a href={`https://t.me/${data.bot}?start=wallet`} target="_blank" rel="noreferrer"
            className="inline-flex h-10 items-center gap-2 rounded-full bg-[#1a7cab] px-5 text-sm font-semibold text-white hover:opacity-90">
            @{data.bot} da to‘ldirish
          </a>
        )}
      </>}>
      <div className="rounded-xl bg-coin-soft p-4">
        <div className="eyebrow !text-coin">Joriy balans</div>
        <div className="mt-1 text-3xl font-semibold tabular-nums">{wallet ? formatCoin(wallet.balance) : '—'}</div>
        <p className="mt-1 text-xs text-muted">
          {wallet?.free_left ? `${wallet.free_left} ta bepul hujjat qoldi · ` : ''}Har bir yangi Word hujjat {formatNumber(wallet?.price ?? 1000)} Ucoin
        </p>
      </div>
      {data && !data.demo_topup && me && (
        <ol className="mt-4 space-y-2 text-sm">
          <li className="flex gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-sunken text-xs font-semibold">1</span><span>To‘lovni amalga oshiring: <b>1 so‘m = 1 Ucoin</b>.</span></li>
          <li className="flex gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-sunken text-xs font-semibold">2</span>
            <span>Telegram ID’ingizni {me.support ? <b>{me.support}</b> : 'owner yoki vakolatli admin'}ga yuboring: <code className="rounded bg-sunken px-1.5 py-0.5 font-mono">{me.id}</code></span></li>
          <li className="flex gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-sunken text-xs font-semibold">3</span><span>Tasdiqlangach balans sayt va botda bir vaqtda yangilanadi.</span></li>
        </ol>
      )}
      {data?.demo_topup && (
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
          {data.amounts.map((a) => (
            <button key={a} type="button" onClick={() => setAmount(a)}
              className={cn('rounded-xl border px-3 py-3 text-sm font-semibold tabular-nums transition-colors',
                a === amount ? 'border-coin bg-coin-soft text-coin' : 'border-line hover:border-line-strong')}>
              +{formatNumber(a)}
            </button>
          ))}
        </div>
      )}
    </Modal>
  );
}
