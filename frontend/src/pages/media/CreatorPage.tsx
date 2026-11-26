import { Activity, AlertCircle, Check, Flame, Sparkles } from 'lucide-react';
import { useMemo, useState } from 'react';
import { evaluateHook, evaluateTitleStrength } from '@/features/content-score/lib/contentMetrics';
import { cn } from '@/shared/lib/utils';
import { Badge, CopyButton, Field, Input, PageHeader, ProgressBar, Textarea } from '@/shared/ui/primitives';

const RATING_TONE = { 'Juda Kuchli': 'ok', Yaxshi: 'brand', "O‘rtacha": 'warn', Zaif: 'danger' } as const;

function Signal({ on, children }: { on: boolean; children: string }) {
  return (
    <div className={cn('flex items-center gap-2 rounded-lg border px-2.5 py-2 text-xs', on ? 'border-ok/30 bg-ok-soft text-ok' : 'border-line text-faint')}>
      <Check className={cn('size-3.5', !on && 'opacity-30')} />{children}
    </div>
  );
}

export function CreatorPage() {
  const [title, setTitle] = useState("1 milliard aylanmadan keyin nima bo‘ladi? QQSga o‘tishdagi 5 ta xavfli xato");
  const [hook, setHook] = useState("Agar siz tadbirkor bo‘lsangiz va hisobingizdan 50 mln so‘mni shunchaki kartaga o‘tkazgan bo‘lsangiz, soliq qanday tekshiradi? Bugun buni ko‘rib chiqamiz.");
  const [topic, setTopic] = useState('Kassa chekini urmaslik oqibatlari');
  const [niche, setNiche] = useState("Chakana do‘kon & Restoran");
  const t = useMemo(() => evaluateTitleStrength(title), [title]);
  const h = useMemo(() => evaluateHook(hook), [hook]);

  const generated = [
    { angle: 'Qo‘rquv & jarima', text: `«Siz ${niche} sohasida ishlayapsizmi? Unda bitta narsani biling: ${topic} sabab Soliq qo‘mitasidan 20 million so‘mdan 50 million so‘mgacha jarima kelishi va hisob raqamingiz bir necha kunga muzlatilishi mumkin. Mana bu xatoni hoziroq tekshirish usuli...»` },
    { angle: 'Pulni tejash & qiziqish', text: `«90% tadbirkorlar ${topic} masalasida ortiqcha soliq to‘laydi. Aslida Soliq Kodeksining tegishli moddasidan to‘g‘ri foydalanib, har oyda o‘rtacha 5-10 million so‘m mablag‘ni qonuniy tejab qolish mumkin. Keling, buni aniq ko‘rib chiqamiz!»` },
    { angle: 'Buxgalterni tekshirish', text: `«Buxgalteringiz sizga '${topic} bo‘yicha hammasi joyida' dedimi? Shoshilmang. Ertaga ertalab unga berishingiz kerak bo‘lgan 3 ta aniq savol bor. Agar ularga javob berolmasa — xavf ostidasiz!»` },
  ];

  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Sarlavha va xuk studiyasi"
        description="Sarlavhaning bosilish ehtimoli (CTR) va dastlabki 15 soniyaning ushlab qolish kuchini yozish jarayonida baholang." />
      <div className="grid gap-5 lg:grid-cols-2">
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><Activity className="size-4 text-faint" />Sarlavha CTR testi</h2>
            <Badge tone={RATING_TONE[t.rating]}>{t.rating} · {t.ctrScore}/100</Badge>
          </div>
          <Textarea rows={2} value={title} onChange={(e) => setTitle(e.target.value)} aria-label="Sarlavha" />
          <ProgressBar label="CTR bahosi" value={t.ctrScore} tone={t.ctrScore >= 65 ? 'ok' : 'brand'} className="mt-3" />
          <p className="mt-1.5 text-xs text-faint">{t.charCount} belgi · ideal 40–75</p>
          <div className="mt-4 grid grid-cols-2 gap-2">
            <Signal on={t.hasNumber}>Aniq raqam</Signal>
            <Signal on={t.hasUrgencyOrWarning}>Ogohlantirish / jarima</Signal>
            <Signal on={t.hasCuriosityOrQuestion}>Qiziqish / savol</Signal>
            <Signal on={t.hasFinanceKeyword}>Soliq kalit so‘zi</Signal>
          </div>
          {t.suggestions.length > 0 && <ul className="mt-4 space-y-1 text-sm text-muted">{t.suggestions.map((s, i) => <li key={i}>• {s}</li>)}</ul>}
        </section>

        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><Flame className="size-4 text-faint" />0–15s xuk testi</h2>
            <Badge tone={h.hookStrengthScore >= 70 ? 'ok' : h.hookStrengthScore >= 50 ? 'warn' : 'danger'}>{h.hookStrengthScore}/100</Badge>
          </div>
          <Textarea rows={4} value={hook} onChange={(e) => setHook(e.target.value)} aria-label="Xuk matni" />
          <p className="mt-2 text-xs text-faint">Kutilayotgan ushlab qolish: <span className="font-semibold text-ink">{h.expectedRetentionSec}+ soniya</span></p>
          <div className="mt-4 space-y-2 text-sm">
            {h.strengths.map((s, i) => <p key={i} className="flex gap-2 text-ok"><Check className="mt-0.5 size-4 shrink-0" />{s}</p>)}
            {h.weaknesses.map((w, i) => <p key={i} className="flex gap-2 text-danger"><AlertCircle className="mt-0.5 size-4 shrink-0" />{w}</p>)}
          </div>
        </section>
      </div>

      <section className="card mt-5 p-5 sm:p-6">
        <h2 className="flex items-center gap-2 text-sm font-semibold"><Sparkles className="size-4 text-media" />Tezkor xuk generatori</h2>
        <p className="mt-1 text-sm text-muted">Mavzu va sohani kiriting — 3 xil psixologik yondashuvdagi xuk tayyor.</p>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <Field label="Mavzu yoki xato"><Input value={topic} onChange={(e) => setTopic(e.target.value)} /></Field>
          <Field label="Soha"><Input value={niche} onChange={(e) => setNiche(e.target.value)} /></Field>
        </div>
        <div className="mt-5 grid gap-3 md:grid-cols-3">
          {generated.map((g) => (
            <div key={g.angle} className="flex flex-col rounded-xl border border-line p-4">
              <Badge tone="media" className="self-start">{g.angle}</Badge>
              <p className="mt-3 flex-1 text-sm leading-relaxed">{g.text}</p>
              <div className="mt-3"><CopyButton text={g.text} label="Xukni olish" /></div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
