import { RequireLogin } from '@/features/auth';
import { Building2, Copy, CreditCard, MapPin, Pencil, Phone, Plus, Search, Trash2, User } from 'lucide-react';
import { useMemo, useState } from 'react';
import { companyApi, useCompanies, type Company } from '@/entities/company';
import { CompanyFormModal } from '@/features/company-form';
import { invalidate } from '@/shared/api/query';
import { copyText } from '@/shared/lib/utils';
import { useOverlay } from '@/shared/ui/overlay';
import { Badge, Button, EmptyState, ErrorState, IconButton, Input, PageHeader, Skeleton } from '@/shared/ui/primitives';

function requisitesText(c: Company) {
  return [c.name, `STIR: ${c.stir}`, c.address && `Manzil: ${c.address}`, c.account && `H/r: ${c.account}`,
    c.bank_name && `Bank: ${c.bank_name}`, c.mfo && `MFO: ${c.mfo}`, c.oked && `OKED: ${c.oked}`,
    c.director && `${c.position || 'Rahbar'}: ${c.director}`, c.phone && `Tel: ${c.phone}`].filter(Boolean).join('\n');
}

export function CompaniesPage() {
  return (
    <RequireLogin title="Firmalaringiz shu yerda saqlanadi" text="Telegram orqali kiring — botdagi firmalaringiz avtomatik ko‘rinadi. Rekvizitlar faqat sizga ko‘rinadi.">
      <CompaniesPageInner />
    </RequireLogin>
  );
}

function CompaniesPageInner() {
  const { data: companies, loading, error, refetch } = useCompanies();
  const { toast, confirm } = useOverlay();
  const [editing, setEditing] = useState<Company | null | undefined>(undefined);
  const [query, setQuery] = useState('');
  const list = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (companies ?? []).filter((c) => !q || `${c.name} ${c.stir} ${c.director}`.toLowerCase().includes(q));
  }, [companies, query]);

  const remove = async (c: Company) => {
    if (!c.id || !(await confirm({ title: 'Firmani o‘chirish?', text: `${c.name} rekvizitlari o‘chiriladi. Yaratilgan hujjatlarga ta’sir qilmaydi.`, confirm: 'O‘chirish', danger: true }))) return;
    try {
      await companyApi.remove(c.id);
      invalidate('companies', 'me');
      toast({ tone: 'ok', title: 'Firma o‘chirildi' });
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    }
  };

  return (
    <>
      <PageHeader eyebrow="iHujjat" title="Firmalarim"
        description="Rekvizitlarni bir marta kiriting — shartnomalarda kerakli tarafga bir bosishda qo‘yiladi."
        actions={<Button variant="primary" icon={Plus} onClick={() => setEditing(null)}>Firma qo‘shish</Button>} />

      {(companies?.length ?? 0) > 3 && (
        <div className="relative mb-4 max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Nom, STIR yoki rahbar…" className="pl-9" />
        </div>
      )}

      {error ? <ErrorState error={error} onRetry={refetch} /> : loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className="h-52 rounded-2xl" />)}</div>
      ) : !companies?.length ? (
        <EmptyState icon={Building2} title="Hali firma qo‘shilmagan"
          text="MCHJ yoki YaTT rekvizitlarini qo‘shing. Soliq.uz yoki orginfo’dan nusxalangan matnni joylasangiz, maydonlar avtomatik ajratiladi."
          action={<Button variant="primary" icon={Plus} onClick={() => setEditing(null)}>Birinchi firmani qo‘shish</Button>} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {list.map((c) => (
            <article key={c.id} className="card flex flex-col p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-sm font-bold text-brand">
                  {c.name.replace(/[«»"'“”]/g, '').trim().slice(0, 2).toUpperCase()}
                </div>
                <div className="-mr-2 -mt-1 flex">
                  <IconButton icon={Copy} label="Rekvizitlarni nusxalash" onClick={async () => { await copyText(requisitesText(c)); toast({ tone: 'ok', title: 'Rekvizitlar nusxalandi' }); }} />
                  <IconButton icon={Pencil} label="Tahrirlash" onClick={() => setEditing(c)} />
                  <IconButton icon={Trash2} label="O‘chirish" className="hover:text-danger" onClick={() => remove(c)} />
                </div>
              </div>
              <h3 className="mt-3 font-semibold leading-snug">{c.name}</h3>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                <Badge tone="neutral" className="font-mono">STIR {c.stir}</Badge>
                {c.oked && <Badge tone="neutral" className="font-mono">OKED {c.oked}</Badge>}
              </div>
              <dl className="mt-4 space-y-2 text-[13px] text-muted">
                {[[User, c.director && `${c.director}${c.position ? ` · ${c.position}` : ''}`], [MapPin, c.address],
                  [CreditCard, c.account && `${c.account}${c.mfo ? ` · MFO ${c.mfo}` : ''}`], [Phone, c.phone]]
                  .map(([Icon, text], i) => {
                    const I = Icon as typeof User;
                    return (
                      <div key={i} className="flex items-start gap-2">
                        <I className="mt-0.5 size-3.5 shrink-0 text-faint" />
                        <dd className={text ? 'min-w-0 break-words' : 'text-faint'}>{(text as string) || 'kiritilmagan'}</dd>
                      </div>
                    );
                  })}
              </dl>
            </article>
          ))}
        </div>
      )}
      <CompanyFormModal open={editing !== undefined} company={editing} onClose={() => setEditing(undefined)} />
    </>
  );
}
