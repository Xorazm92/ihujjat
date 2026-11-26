/** Studiyada taraf rekvizitlarini firma bazasidan yoki joylangan matndan to‘ldirish. */
import { Building2, ClipboardList, Plus } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useCompanies } from '@/entities/company';
import { openLogin, useSession } from '@/entities/user';
import { templateApi, type Answers, type Role } from '@/entities/template';
import { CompanyFormModal } from '@/features/company-form';
import { REQUISITE_PLACEHOLDER } from '@/features/requisite-import';
import { ApiError } from '@/shared/api/http';
import { useOverlay } from '@/shared/ui/overlay';
import { Button, Field, Segmented, Select, Textarea } from '@/shared/ui/primitives';

export function AutofillPanel({ templateId, roles, companyId, role, onSelect, onApply }: {
  templateId: string; roles: Role[]; companyId: string; role: string;
  onSelect: (companyId: string, role: string) => void; onApply: (answers: Answers) => void;
}) {
  const { guest, me } = useSession();
  // Faqat kirgan foydalanuvchi aniq bo‘lganda: sessiya yuklanayotganda (guest=false) mehmon uchun 401 so‘rov ketmasin
  const { data: companies = [] } = useCompanies(!!me);
  const { toast } = useOverlay();
  const [mode, setMode] = useState<'company' | 'text'>('company');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [creating, setCreating] = useState(false);
  const activeRole = role || roles[0]?.id || '';

  useEffect(() => {
    if (!role && roles[0]) onSelect(companyId, roles[0].id);
  }, [role, roles, companyId, onSelect]);

  const apply = async (cid = companyId, r = activeRole) => {
    if (!r || (mode === 'company' && !cid) || (mode === 'text' && !text.trim())) return;
    setBusy(true);
    try {
      const res = await templateApi.autofill(templateId, mode === 'company' ? { role: r, company_id: cid } : { role: r, text });
      onApply(res.answers);
      const roleTitle = roles.find((x) => x.id === r)?.title ?? '';
      toast(res.filled
        ? { tone: 'ok', title: `${res.filled} ta maydon to‘ldirildi`, text: roleTitle }
        : { tone: 'info', title: 'Mos maydon topilmadi', text: 'Bu tarafda firma rekvizitlari so‘ralmagan.' });
    } catch (e) {
      toast({ tone: 'error', title: e instanceof ApiError ? e.message : 'Xatolik' });
    } finally {
      setBusy(false);
    }
  };

  if (!roles.length) return null;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Segmented size="sm" value={mode} onChange={setMode} options={[
          { value: 'company', label: <span className="flex items-center gap-1.5"><Building2 className="size-3.5" />Firmalarim</span> },
          { value: 'text', label: <span className="flex items-center gap-1.5"><ClipboardList className="size-3.5" />Matndan</span> },
        ]} />
      </div>
      <Field label="Qaysi taraf?" htmlFor="af-role">
        <Select id="af-role" value={activeRole} onChange={(e) => onSelect(companyId, e.target.value)}>
          {roles.map((r) => <option key={r.id} value={r.id}>{r.title} · {r.fields.length} maydon</option>)}
        </Select>
      </Field>
      {mode === 'company' ? (
        <Field label="Firma" htmlFor="af-company" aside={<button type="button" className="min-h-6 px-1 text-xs font-medium text-brand hover:underline" onClick={() => setCreating(true)}>+ Yangi</button>}>
          {guest ? (
            <Button className="w-full" onClick={() => openLogin('Saqlangan firmalaringizdan foydalanish uchun kiring.')}>Kirish — firmalarim bilan to‘ldirish</Button>
          ) : companies.length ? (
            <Select id="af-company" value={companyId} onChange={(e) => onSelect(e.target.value, activeRole)}>
              <option value="">Firmani tanlang…</option>
              {companies.map((c) => <option key={c.id} value={c.id}>{c.name} · {c.stir}</option>)}
            </Select>
          ) : (
            <Button className="w-full" icon={Plus} onClick={() => setCreating(true)}>Birinchi firmani qo‘shish</Button>
          )}
        </Field>
      ) : (
        <Textarea rows={5} value={text} onChange={(e) => setText(e.target.value)} placeholder={REQUISITE_PLACEHOLDER}
          className="font-mono text-xs" aria-label="Rekvizitlar matni" />
      )}
      <Button className="w-full" variant="primary" loading={busy}
        disabled={mode === 'company' ? guest || !companyId : !text.trim()} onClick={() => apply()}>
        Rekvizitlarni qo‘yish
      </Button>
      <CompanyFormModal open={creating} onClose={() => setCreating(false)}
        onSaved={(c) => { if (c.id) { setMode('company'); onSelect(c.id, activeRole); } }} />
    </div>
  );
}
