/** Shablon maydonlari formasi: guruhlar, filtr, turga mos kiritish, inline xatolar, Enter → keyingi maydon. */
import { CalendarDays, Check, ChevronDown, Search } from 'lucide-react';
import { type KeyboardEvent, memo, useMemo, useState } from 'react';
import type { Answers, FieldErrors, Template, TemplateField } from '@/entities/template';
import { cn } from '@/shared/lib/utils';
import { Input, Segmented, Select } from '@/shared/ui/primitives';

export const fieldDomId = (id: string) => `f-${id}`;

function focusNext(current: string) {
  const all = Array.from(document.querySelectorAll<HTMLElement>('[data-form-field]'));
  const i = all.findIndex((el) => el.dataset.formField === current);
  all[i + 1]?.focus();
}

function formatDateTyping(value: string) {
  const digits = value.replace(/\D/g, '').slice(0, 8);
  return [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4, 8)].filter(Boolean).join('.');
}

const today = () => {
  const d = new Date();
  return `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')}.${d.getFullYear()}`;
};

const FieldInput = memo(function FieldInput({ field, value, error, active, onChange, onFocus }: {
  field: TemplateField; value: string; error?: string; active: boolean;
  onChange: (id: string, v: string) => void; onFocus: (id: string) => void;
}) {
  const id = fieldDomId(field.id);
  const filled = value.trim().length > 0;
  const common = {
    id,
    'data-form-field': field.id,
    onFocus: () => onFocus(field.id),
    onKeyDown: (e: KeyboardEvent<HTMLElement>) => {
      if (e.key === 'Enter' && !(e.target instanceof HTMLTextAreaElement)) { e.preventDefault(); focusNext(field.id); }
    },
  };
  const status = error ? 'invalid' : filled ? 'ok' : 'empty';

  let control;
  if (field.kind === 'choice' && field.choices.length <= 3 && field.choices.every((c) => c.length < 28)) {
    control = (
      <div {...common} tabIndex={-1} className="outline-none">
        <Segmented value={value as string} onChange={(v) => onChange(field.id, v)} options={field.choices.map((c) => ({ value: c, label: c }))} />
      </div>
    );
  } else if (field.kind === 'choice') {
    control = (
      <Select {...common} value={value} invalid={!!error} onChange={(e) => onChange(field.id, e.target.value)}>
        <option value="">Tanlang…</option>
        {field.choices.map((c) => <option key={c} value={c}>{c}</option>)}
      </Select>
    );
  } else if (field.kind === 'date') {
    control = (
      <div className="relative">
        <Input {...common} value={value} invalid={!!error} inputMode="numeric" placeholder="KK.OO.YYYY" className="pr-20 font-mono"
          onChange={(e) => onChange(field.id, /[a-zA-Zа-яА-Я]/.test(e.target.value) ? e.target.value : formatDateTyping(e.target.value))} />
        <button type="button" tabIndex={-1} onClick={() => onChange(field.id, today())}
          className="absolute inset-y-1 right-1 flex items-center gap-1 rounded-lg px-2 text-xs font-medium text-muted hover:bg-sunken hover:text-ink">
          <CalendarDays className="size-3.5" />Bugun
        </button>
      </div>
    );
  } else {
    const numeric = field.kind === 'digits' || field.kind === 'money' || field.kind === 'day';
    control = (
      <div className="relative">
        <Input {...common} value={value} invalid={!!error} inputMode={numeric ? 'numeric' : undefined}
          maxLength={field.digits ? field.digits + 6 : 500} placeholder={field.hint || (field.optional ? 'Ixtiyoriy — bo‘sh qoldirish mumkin' : '')}
          className={cn(numeric && 'font-mono', !!field.digits && 'pr-14')}
          onChange={(e) => onChange(field.id, e.target.value)} />
        {field.digits && (
          <span className={cn('pointer-events-none absolute inset-y-0 right-3 flex items-center font-mono text-[11px]',
            value.replace(/\s/g, '').length === field.digits ? 'text-ok' : 'text-faint')}>
            {value.replace(/\s/g, '').length}/{field.digits}
          </span>
        )}
      </div>
    );
  }

  return (
    <div className={cn('rounded-2xl px-3 py-2.5 transition-colors', active ? 'bg-brand-soft/70 ring-1 ring-brand/30' : 'hover:bg-sunken/70')}>
      <div className="mb-1.5 flex items-start gap-2">
        <span className={cn('mt-[3px] grid size-4 shrink-0 place-items-center rounded-full text-white',
          status === 'ok' ? 'bg-ok' : status === 'invalid' ? 'bg-danger' : 'border border-line-strong bg-transparent')}>
          {status === 'ok' && <Check className="size-2.5" strokeWidth={3} />}
          {status === 'invalid' && <span className="text-[10px] font-bold leading-none">!</span>}
        </span>
        <label htmlFor={id} className="min-w-0 flex-1 text-[13px] leading-snug text-ink" title={field.original_label}>
          {field.label}
          {field.optional && <span className="ml-1.5 text-[11px] text-faint">ixtiyoriy</span>}
        </label>
      </div>
      <div className="pl-6">
        {control}
        {error && <p className="mt-1 text-xs text-danger">{error}</p>}
      </div>
    </div>
  );
});

export function TemplateForm({ template, answers, errors, showErrorsFor, activeField, onChange, onFocusField }: {
  template: Template; answers: Answers; errors: FieldErrors; showErrorsFor: (id: string) => boolean;
  activeField: string | null; onChange: (id: string, value: string) => void; onFocusField: (id: string) => void;
}) {
  const [filter, setFilter] = useState('');
  const [onlyEmpty, setOnlyEmpty] = useState(false);
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  const groups = useMemo(() => {
    const q = filter.trim().toLowerCase();
    return template.groups.map((g) => {
      const all = template.fields.filter((f) => f.group === g.id);
      const visible = all.filter((f) => (!q || f.label.toLowerCase().includes(q) || f.original_label.toLowerCase().includes(q))
        && (!onlyEmpty || !answers[f.id]?.trim() || !!errors[f.id]));
      const done = all.filter((f) => answers[f.id]?.trim() && !errors[f.id]).length;
      return { ...g, all, visible, done };
    });
  }, [template, filter, onlyEmpty, answers, errors]);

  return (
    <div>
      <div className="sticky top-[var(--header-h)] z-10 flex items-center gap-2 border-b border-line bg-surface/95 px-3 py-2.5 backdrop-blur">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
          <Input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="Maydon qidirish…" className="h-9 pl-9" aria-label="Maydon qidirish" />
        </div>
        <button type="button" onClick={() => setOnlyEmpty((v) => !v)}
          className={cn('h-9 shrink-0 rounded-full border px-3.5 text-xs font-medium transition-colors',
            onlyEmpty ? 'border-brand bg-brand-soft text-brand' : 'border-line text-muted hover:text-ink')}>
          Faqat to‘ldirilmagan
        </button>
      </div>
      <div className="space-y-2 p-2">
        {groups.map((g) => g.visible.length > 0 && (
          <section key={g.id} className="rounded-2xl">
            <button type="button" onClick={() => setCollapsed((c) => ({ ...c, [g.id]: !c[g.id] }))}
              className="flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left hover:bg-sunken/60">
              <span className="text-[13px] font-semibold">{g.title}</span>
              <span className="flex items-center gap-2 text-xs tabular-nums text-faint">
                {g.done}/{g.all.length}
                <ChevronDown className={cn('size-4 transition-transform', collapsed[g.id] && '-rotate-90')} />
              </span>
            </button>
            {!collapsed[g.id] && (
              <div className="space-y-0.5">
                {g.visible.map((f) => (
                  <FieldInput key={f.id} field={f} value={answers[f.id] ?? ''} active={activeField === f.id}
                    error={showErrorsFor(f.id) ? errors[f.id] : undefined} onChange={onChange} onFocus={onFocusField} />
                ))}
              </div>
            )}
          </section>
        ))}
        {groups.every((g) => !g.visible.length) && (
          <p className="px-3 py-10 text-center text-sm text-muted">{onlyEmpty ? 'Barcha maydonlar to‘ldirilgan 🎉' : 'Maydon topilmadi.'}</p>
        )}
      </div>
    </div>
  );
}
