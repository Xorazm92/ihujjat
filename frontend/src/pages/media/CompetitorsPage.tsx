import { CheckCircle2, Flame, Layers, Lightbulb, MessageSquare, XCircle } from 'lucide-react';
import { COMPETITOR_ANALYSIS_DATA } from '@/entities/competitor';
import { useSearchParam } from '@/shared/lib/router';
import { cn } from '@/shared/lib/utils';
import { Badge, PageHeader, SectionTitle } from '@/shared/ui/primitives';

const FUNNEL = [
  ['TOFU · 1–4 darslar', 'Og‘riqni ko‘rsatish va tanlov', 'Tadbirkorlarning eng katta xatolari, YaTT vs MCHJ, 4% vs 12% QQS — keng auditoriya jalb qilinadi.'],
  ['MOFU · 5–7 darslar', 'Amaliy vositalar va nazorat', 'Didox, E-imzo, birlamchi hujjatlar, kameral tekshiruv — ekspertlikka ishonch shakllanadi.'],
  ['BOFU · 8–10 darslar', 'ROI va bepul audit', 'Shtat vs autsorsing foydasi, qonuniy pul yechish, 2026 yo‘l xaritasi va FinCo’ga murojaat.'],
];

export function CompetitorsPage() {
  const [handle, setHandle] = useSearchParam('kanal', COMPETITOR_ANALYSIS_DATA[COMPETITOR_ANALYSIS_DATA.length - 1].handle);
  const ch = COMPETITOR_ANALYSIS_DATA.find((c) => c.handle === handle) ?? COMPETITOR_ANALYSIS_DATA[0];
  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Raqobatchilar tahlili"
        description="YouTube’dagi 5 ta yetakchi kanal: kuchli va zaif tomonlari, tomoshabin izohlari va FinCo uchun imkoniyat." />
      <div className="mb-6 grid gap-4 md:grid-cols-2">
        <div className="card border-l-4 border-l-danger p-5">
          <p className="flex items-center gap-2 text-sm font-semibold text-danger"><XCircle className="size-4" />Qizil okean — raqobatchilar xatosi</p>
          <ul className="mt-3 space-y-1.5 text-sm text-muted">
            <li>• Kontent ijrochi buxgalterlar uchun (1C tugmalari) — tadbirkorga qiziq emas.</li>
            <li>• Byurokratik, og‘ir til; dinamik montaj yo‘q.</li>
            <li>• Dastlabki 15 soniya salomlashish va obuna so‘rashga ketadi.</li>
            <li>• Voronka va bepul cheklistlar yo‘q.</li>
          </ul>
        </div>
        <div className="card border-l-4 border-l-ok p-5">
          <p className="flex items-center gap-2 text-sm font-semibold text-ok"><CheckCircle2 className="size-4" />Moviy okean — FinCo pozitsiyasi</p>
          <ul className="mt-3 space-y-1.5 text-sm text-muted">
            <li>• To‘g‘ridan-to‘g‘ri biznes egalariga: pulni asrash, jarimadan qutulish.</li>
            <li>• 10 qismli kinematografik seriya va infografika.</li>
            <li>• Har darsda og‘riq va aniq raqamli yechim.</li>
            <li>• Yakunda bepul audit va autsorsingga tabiiy o‘tish.</li>
          </ul>
        </div>
      </div>

      <div className="mb-5 flex gap-2 overflow-x-auto pb-1">
        {COMPETITOR_ANALYSIS_DATA.map((c) => (
          <button key={c.handle} type="button" onClick={() => setHandle(c.handle)}
            className={cn('min-w-52 shrink-0 rounded-2xl border p-3.5 text-left transition-colors',
              c.handle === ch.handle ? 'border-media/50 bg-surface shadow-card ring-1 ring-media/30' : 'border-line bg-surface/60 hover:bg-surface')}>
            <div className="flex items-center justify-between gap-2 text-[11px]"><Badge tone={c.handle === ch.handle ? 'media' : 'neutral'}>{c.focusAudience}</Badge><span className="text-faint">{c.subscribersApprox}</span></div>
            <p className="mt-2 line-clamp-1 text-sm font-semibold">{c.name}</p>
            <p className="font-mono text-xs text-faint">{c.handle}</p>
          </button>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-ok"><CheckCircle2 className="size-4" />Kuchli tomonlari — o‘rganish kerak</p>
          <ul className="space-y-1.5 text-sm text-muted">{ch.strengths.map((s, i) => <li key={i}>• {s}</li>)}</ul>
        </div>
        <div className="card p-5">
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-danger"><XCircle className="size-4" />Zaif tomonlari — FinCo qanday yutadi</p>
          <ul className="space-y-1.5 text-sm text-muted">{ch.weaknesses.map((s, i) => <li key={i}>• {s}</li>)}</ul>
        </div>
        <div className="card p-5">
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold"><Flame className="size-4 text-warn" />Eng ko‘p ko‘rilgan mavzular</p>
          <ol className="space-y-1.5 text-sm">{ch.topVideoTopics.map((s, i) => <li key={i} className="flex gap-2"><span className="w-5 text-faint">{i + 1}.</span>{s}</li>)}</ol>
        </div>
        <div className="card p-5">
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold"><MessageSquare className="size-4 text-brand" />Izohlar tahlili</p>
          <div className="space-y-2">{ch.commentInsights.map((s, i) => <p key={i} className="rounded-xl bg-sunken px-3 py-2 text-sm italic text-muted">{s}</p>)}</div>
        </div>
      </div>
      <div className="card mt-4 flex gap-3 border-l-4 border-l-media p-5">
        <Lightbulb className="mt-0.5 size-5 shrink-0 text-media" />
        <div><p className="text-sm font-semibold">FinCo uchun strategik xulosa</p><p className="mt-1 text-sm text-muted">{ch.finCoOpportunity}</p></div>
      </div>

      <div className="mt-8"><SectionTitle icon={Layers}>10 ta video psixologiyasi — ta’limiy savdo voronkasi</SectionTitle></div>
      <div className="grid gap-3 md:grid-cols-3">
        {FUNNEL.map(([stage, title, text]) => (
          <div key={stage} className="card p-5">
            <p className="font-mono text-xs text-media">{stage}</p>
            <p className="mt-2 text-sm font-semibold">{title}</p>
            <p className="mt-1 text-sm text-muted">{text}</p>
          </div>
        ))}
      </div>
    </>
  );
}
