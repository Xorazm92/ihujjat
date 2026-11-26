/** Firma qo‘shish / tahrirlash: maydon validatsiyasi + rekvizitlarni matndan import. */
import { ChevronDown, Save, Wand2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { COMPANY_FIELDS, companyApi, EMPTY_COMPANY, validateCompany, type Company } from '@/entities/company';
import { RequisiteImport } from '@/features/requisite-import';
import { ApiError } from '@/shared/api/http';
import { invalidate } from '@/shared/api/query';
import { cn } from '@/shared/lib/utils';
import { Modal, useOverlay } from '@/shared/ui/overlay';
import { Button, Field, Input } from '@/shared/ui/primitives';

export function CompanyFormModal({ open, onClose, company, onSaved }: {
  open: boolean; onClose: () => void; company?: Company | null; onSaved?: (c: Company) => void;
}) {
  const { toast } = useOverlay();
  const [form, setForm] = useState<Company>(EMPTY_COMPANY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [touched, setTouched] = useState(false);
  const [saving, setSaving] = useState(false);
  const [showImport, setShowImport] = useState(false);

  useEffect(() => {
    if (open) {
      setForm({ ...EMPTY_COMPANY, ...(company ?? {}) });
      setErrors({});
      setTouched(false);
      setShowImport(!company);
    }
  }, [open, company]);

  const set = (key: keyof Company, value: string) => {
    const next = { ...form, [key]: value };
    setForm(next);
    if (touched) setErrors(validateCompany(next));
  };

  const submit = async () => {
    setTouched(true);
    const local = validateCompany(form);
    setErrors(local);
    if (Object.keys(local).length) return;
    setSaving(true);
    try {
      const saved = company?.id ? await companyApi.update(company.id, form) : await companyApi.create(form);
      invalidate('companies', 'me');
      toast({ tone: 'ok', title: company?.id ? 'Firma yangilandi' : 'Firma saqlandi', text: saved.name });
      onSaved?.(saved);
      onClose();
    } catch (e) {
      if (e instanceof ApiError && Object.keys(e.fields).length) setErrors(e.fields);
      else toast({ tone: 'error', title: (e as Error).message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} size="lg"
      title={company?.id ? 'Firmani tahrirlash' : 'Yangi firma'}
      description="Rekvizitlar bir marta saqlanadi va shartnomalarda bir bosishda to‘ldiriladi."
      footer={<>
        <Button onClick={onClose}>Bekor qilish</Button>
        <Button variant="primary" icon={Save} loading={saving} onClick={submit}>Saqlash</Button>
      </>}>
      <div className="mb-5 rounded-xl border border-line bg-sunken/60">
        <button type="button" onClick={() => setShowImport((v) => !v)}
          className="flex w-full items-center justify-between gap-2 px-4 py-3 text-left text-sm font-medium">
          <span className="flex items-center gap-2"><Wand2 className="size-4 text-brand" />Rekvizitlarni matndan olish</span>
          <ChevronDown className={cn('size-4 text-faint transition-transform', showImport && 'rotate-180')} />
        </button>
        {showImport && (
          <div className="border-t border-line px-4 pb-4 pt-3">
            <RequisiteImport compact onParsed={(parsed, warnings) => {
              setForm((f) => ({ ...f, ...parsed }));
              setShowImport(false);
              toast({ tone: 'ok', title: `${Object.keys(parsed).length} ta maydon to‘ldirildi`, text: warnings[0] ?? 'Tekshirib, saqlang.' });
            }} />
          </div>
        )}
      </div>
      <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); submit(); }}>
        {COMPANY_FIELDS.map((f) => (
          <div key={f.key} className={f.wide ? 'sm:col-span-2' : ''}>
            <Field label={f.label} required={f.required} error={errors[f.key]} htmlFor={`company-${f.key}`}
              hint={f.digits ? `${f.digits} ta raqam` : undefined}>
              <Input id={`company-${f.key}`} value={String(form[f.key] ?? '')} placeholder={f.placeholder}
                inputMode={f.digits ? 'numeric' : undefined} maxLength={f.digits ? f.digits + 4 : 500}
                className={f.digits ? 'font-mono' : ''} invalid={!!errors[f.key]}
                onChange={(e) => set(f.key, e.target.value)} />
            </Field>
          </div>
        ))}
        <button type="submit" hidden />
      </form>
    </Modal>
  );
}
