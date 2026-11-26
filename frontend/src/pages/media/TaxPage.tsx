import { AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import { useMemo, useState } from 'react';
import { calculateBusinessTaxes, ONE_BILLION_UZS, type TaxCalculationInput } from '@/features/tax-calculator/lib/taxCalculator';
import { cn, formatNumber, formatSom } from '@/shared/lib/utils';
import { Field, Input, PageHeader, Segmented, Switch } from '@/shared/ui/primitives';

type BizType = TaxCalculationInput['businessType'];
const PRESETS: { label: string; v: [number, number, boolean, number, number, BizType] }[] = [
  { label: 'Chakana do‘kon · 450 mln', v: [450, 40, true, 2, 4, 'YATT'] },
  { label: 'Ulgurji savdo · 850 mln', v: [850, 80, true, 4, 5, 'MCHJ'] },
  { label: '1,4 mlrd · QQS majburiy', v: [1400, 75, true, 6, 6, 'MCHJ'] },
  { label: 'IT frilanser · 80 mln', v: [80, 10, false, 0, 0, 'SELF_EMPLOYED'] },
];
const SYSTEM_LABEL = {
  QQS_VA_FOYDA: 'QQS 12% + foyda solig‘i 15%',
  AYLANMA_SOLIQ: 'Aylanmadan olinadigan soliq 4%',
  SELF_EMPLOYED_ZERO: 'O‘zini o‘zi band qilish · 0%',
  YATT_QATIY: 'YaTT qat’iy soliq',
};

function Range({ value, onChange, min, max, step, marks, label, valueText }: { value: number; onChange: (v: number) => void; min: number; max: number; step: number; marks?: string[]; label: string; valueText: string }) {
  return (
    <div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))}
        aria-label={label} aria-valuetext={valueText}
        className="h-2 w-full cursor-pointer appearance-none rounded-full bg-sunken accent-[var(--c-brand)]" />
      {marks && <div className="mt-1 flex justify-between text-[11px] text-faint">{marks.map((m) => <span key={m}>{m}</span>)}</div>}
    </div>
  );
}

export function TaxPage() {
  const [revenue, setRevenue] = useState(850);
  const [expense, setExpense] = useState(65);
  const [official, setOfficial] = useState(true);
  const [employees, setEmployees] = useState(3);
  const [salary, setSalary] = useState(4.5);
  const [type, setType] = useState<BizType>('MCHJ');
  const r = useMemo(() => calculateBusinessTaxes({
    annualRevenueUZS: revenue * 1e6, expenseRatePercent: expense, hasOfficialExpenses: official,
    employeesCount: employees, averageSalaryUZS: salary * 1e6, businessType: type,
  }), [revenue, expense, official, employees, salary, type]);
  const apply = ([a, b, c, d, e, f]: (typeof PRESETS)[number]['v']) => { setRevenue(a); setExpense(b); setOfficial(c); setEmployees(d); setSalary(e); setType(f); };
  const over = r.isOverOneBillion;
  const parts = [
    { label: 'Aylanma solig‘i', value: r.turnoverTax, color: 'bg-brand' },
    { label: 'QQS (12%)', value: r.vatTax, color: 'bg-warn' },
    { label: 'Foyda solig‘i (15%)', value: r.profitTax, color: 'bg-danger' },
    { label: 'Dividend (5%)', value: r.dividendTax, color: 'bg-media' },
    { label: 'Ish haqi soliqlari', value: r.salaryTaxes, color: 'bg-ok' },
  ];

  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Soliq simulyatori"
        description={`4% aylanma solig‘i va QQS tizimini jonli taqqoslash. ${formatNumber(ONE_BILLION_UZS)} so‘m chegarasi — 3- va 4-darslar uchun ekranga chiqariladigan vosita.`} />
      <div className="mb-5 flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button key={p.label} type="button" onClick={() => apply(p.v)}
            className="rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-medium text-muted hover:border-line-strong hover:text-ink">{p.label}</button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
        <div className="card space-y-6 p-5 sm:p-6">
          <Field label="Tashkiliy-huquqiy shakl">
            <Segmented value={type} onChange={setType} options={[{ value: 'MCHJ', label: 'MCHJ' }, { value: 'YATT', label: 'YaTT' }, { value: 'SELF_EMPLOYED', label: 'O‘zini o‘zi band' }]} />
          </Field>
          <Field label="Yillik aylanma" aside={<span className={cn('font-mono text-sm font-semibold', revenue > 1000 ? 'text-warn' : 'text-brand')}>{formatNumber(revenue)} mln</span>}>
            <Range label="Yillik aylanma" valueText={`${formatNumber(revenue)} mln so‘m`} value={revenue} onChange={setRevenue} min={10} max={3000} step={10} marks={['10 mln', '1 mlrd — chegara', '3 mlrd']} />
          </Field>
          <Field label="Xarajatlar ulushi" aside={<span className="font-mono text-sm font-semibold">{expense}%</span>}>
            <Range label="Xarajatlar ulushi" valueText={`${expense} foiz`} value={expense} onChange={setExpense} min={5} max={95} step={5} />
          </Field>
          <div className="flex items-center justify-between gap-4 rounded-xl bg-sunken p-3.5">
            <div>
              <p className="text-sm font-medium">Xarajatlar rasmiy (Didox e-faktura)</p>
              <p className="text-xs text-muted">Hujjatlashtirilmagan xarajat chegirilmaydi</p>
            </div>
            <Switch checked={official} onChange={setOfficial} label="Rasmiy xarajatlar" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Xodimlar soni"><Input type="number" min={0} max={500} value={employees} onChange={(e) => setEmployees(Math.max(0, Number(e.target.value)))} /></Field>
            <Field label="O‘rtacha oylik, mln"><Input type="number" min={0} step={0.5} value={salary} onChange={(e) => setSalary(Math.max(0, Number(e.target.value)))} /></Field>
          </div>
        </div>

        <div className="space-y-4">
          <div className={cn('card border-l-4 p-5', over ? 'border-l-warn' : 'border-l-ok')}>
            <div className="eyebrow">Tavsiya etiladigan rejim</div>
            <p className={cn('mt-1 text-lg font-semibold', over ? 'text-warn' : 'text-ok')}>{SYSTEM_LABEL[r.recommendedSystem]}</p>
            <p className="mt-2 flex gap-2 text-sm text-muted">{over ? <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warn" /> : <Info className="mt-0.5 size-4 shrink-0" />}{r.keyWarning}</p>
          </div>
          <div className="card p-5">
            <div className="flex items-end justify-between gap-3">
              <div>
                <div className="eyebrow">Yillik jami soliq yuklamasi</div>
                <div className="mt-1 text-3xl font-semibold tabular-nums tracking-tight">{formatSom(r.totalTaxBurden)}</div>
              </div>
              <div className="text-right">
                <div className="text-2xl font-semibold tabular-nums">{r.effectiveTaxRatePercent}%</div>
                <div className="text-xs text-faint">aylanmaga nisbatan</div>
              </div>
            </div>
            <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-sunken">
              {parts.map((p) => p.value > 0 && <div key={p.label} className={p.color} style={{ width: `${(p.value / Math.max(1, r.totalTaxBurden)) * 100}%` }} title={p.label} />)}
            </div>
            <dl className="mt-4 divide-y divide-line">
              {parts.map((p) => (
                <div key={p.label} className="flex items-center justify-between py-2 text-sm">
                  <dt className="flex items-center gap-2 text-muted"><span className={cn('size-2.5 rounded-sm', p.color)} />{p.label}</dt>
                  <dd className={cn('font-mono tabular-nums', !p.value && 'text-faint')}>{formatSom(p.value)}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="card p-5">
            <p className="mb-2 flex items-center gap-2 text-sm font-semibold"><CheckCircle2 className="size-4 text-ok" />Maslahat (video xulosasi uchun)</p>
            <ul className="space-y-1.5 text-sm text-muted">{r.savingsTips.map((t, i) => <li key={i} className="flex gap-2"><span className="text-ok">•</span>{t}</li>)}</ul>
          </div>
          <p className="px-1 text-xs text-faint">Hisob soddalashtirilgan va ta’limiy maqsadda. Aniq qaror uchun buxgalter bilan maslahatlashing.</p>
        </div>
      </div>
    </>
  );
}
