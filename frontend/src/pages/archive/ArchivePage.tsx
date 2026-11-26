import { RequireLogin } from '@/features/auth';
import { Archive, CopyPlus, CreditCard, Download, RefreshCw, Search, Send } from 'lucide-react';
import { useMemo, useState } from 'react';
import { archiveApi, download, studioTarget, useArchive } from '@/entities/archive';
import { useSession } from '@/entities/user';
import { seedDraft } from '@/features/document-draft';
import { ApiError } from '@/shared/api/http';
import { invalidate } from '@/shared/api/query';
import { navigate } from '@/shared/lib/router';
import { formatDate, storage } from '@/shared/lib/utils';
import { useOverlay } from '@/shared/ui/overlay';
import { Badge, Button, EmptyState, ErrorState, IconButton, Input, PageHeader, Skeleton } from '@/shared/ui/primitives';

export function ArchivePage() {
  return (
    <RequireLogin title="Hujjatlaringiz arxivi" text="Kirgandan keyin sayt va botda yaratgan barcha Word hujjatlaringiz shu yerda bo‘ladi.">
      <ArchivePageInner />
    </RequireLogin>
  );
}

function ArchivePageInner() {
  const { data, loading, error, refetch } = useArchive();
  const { toast } = useOverlay();
  const [query, setQuery] = useState('');
  const { me } = useSession();
  const [sending, setSending] = useState<number | null>(null);
  const [paying, setPaying] = useState<number | null>(null);
  const telegram = me?.auth === 'telegram';

  const send = async (seq: number) => {
    setSending(seq);
    try {
      await archiveApi.sendToTelegram(seq);
      toast({ tone: 'ok', title: 'Telegramga yuborildi', text: 'Bot chatingizni tekshiring.' });
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    } finally {
      setSending(null);
    }
  };
  const pay = async (seq: number) => {
    setPaying(seq);
    try {
      await archiveApi.pay(seq);
      invalidate('archive', 'me', 'wallet');
      toast({ tone: 'ok', title: 'To‘lov qabul qilindi', text: 'Hujjatni endi yuklab olishingiz mumkin.' });
    } catch (e) {
      const short = e instanceof ApiError && e.status === 402;
      toast({ tone: 'error', title: short ? 'Hisobda mablag‘ yetarli emas' : (e as Error).message, text: short ? (e as Error).message : undefined,
        action: short ? { label: 'Hisobim', run: () => navigate('/wallet') } : undefined });
    } finally {
      setPaying(null);
    }
  };
  const list = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (data ?? []).filter((d) => !q || `${d.title} ${d.document_id} ${d.template_id}`.toLowerCase().includes(q));
  }, [data, query]);

  const reuse = async (seq: number) => {
    try {
      const detail = await archiveApi.detail(seq);
      const target = studioTarget(detail.template_id);
      seedDraft(target.id, detail.answers);
      if (target.issuer) storage.set(`ih.issuer.${target.id}`, target.issuer);
      navigate(`/studio/${target.id}`);
      toast({ tone: 'info', title: 'Javoblar nusxalandi', text: 'O‘zgartiring va yangi hujjat yarating.' });
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    }
  };

  return (
    <>
      <PageHeader eyebrow="iHujjat" title="Hujjatlarim"
        description="Yaratilgan barcha Word hujjatlar. Har biri yagona raqamga ega va qayta yuklab olinadi."
        actions={<IconButton icon={RefreshCw} label="Yangilash" onClick={() => refetch()} />} />
      <div className="relative mb-4 max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
        <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Nom yoki HJ-raqam…" className="pl-9" />
      </div>
      {error ? <ErrorState error={error} onRetry={refetch} /> : loading ? (
        <div className="card divide-y divide-line">{Array.from({ length: 5 }, (_, i) => <div key={i} className="p-4"><Skeleton className="h-5 w-2/3" /></div>)}</div>
      ) : !data?.length ? (
        <EmptyState icon={Archive} title="Hozircha hujjat yo‘q" text="Katalogdan shablon tanlab, birinchi hujjatingizni yarating."
          action={<Button variant="primary" onClick={() => navigate('/catalog')}>Katalogga o‘tish</Button>} />
      ) : (
        <div className="card overflow-hidden">
          <div className="hidden grid-cols-[160px_1fr_150px_auto] gap-4 border-b border-line bg-sunken/60 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-faint md:grid">
            <span>Raqam</span><span>Hujjat</span><span>Sana</span><span className="w-[300px]" />
          </div>
          <ul className="divide-y divide-line">
            {list.map((d) => (
              <li key={d.seq} className="grid gap-2 px-4 py-3.5 md:grid-cols-[160px_1fr_150px_auto] md:items-center md:gap-4">
                <span className="font-mono text-xs font-medium text-brand">{d.document_id}</span>
                <div className="min-w-0">
                  <p className="flex min-w-0 items-center gap-2 text-sm font-medium">
                    <span className="truncate" title={d.title}>{d.title}</span>
                    {d.paid === false && <Badge tone="warn">To‘lanmagan</Badge>}
                  </p>
                  <p className="truncate text-xs text-faint">{d.template_id.startsWith('sp_') ? 'Maxsus bo‘lim' : /^\d{16}$/.test(d.template_id) ? 'Admin shabloni' : `Shablon № ${d.template_id}`}</p>
                </div>
                <span className="text-xs tabular-nums text-muted">{formatDate(d.created_at)}</span>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="ghost" icon={CopyPlus} onClick={() => reuse(d.seq)}>Nusxa asosida</Button>
                  {d.paid === false ? (
                    <Button size="sm" variant="primary" icon={CreditCard} loading={paying === d.seq} onClick={() => pay(d.seq)}
                      title="Texnik uzilish sababli to‘lov o‘tmagan. Bir marta to‘lanadi.">To‘lash</Button>
                  ) : (
                    <>
                      {telegram && <Button size="sm" variant="ghost" icon={Send} loading={sending === d.seq} onClick={() => send(d.seq)} title="Bot chatiga yuborish">Telegram</Button>}
                      <Button size="sm" icon={Download} onClick={() => download(d.seq)}>.docx</Button>
                    </>
                  )}
                </div>
              </li>
            ))}
            {!list.length && <li className="px-4 py-10 text-center text-sm text-muted">Qidiruv bo‘yicha hujjat topilmadi.</li>}
          </ul>
        </div>
      )}
    </>
  );
}
