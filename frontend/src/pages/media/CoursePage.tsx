import { AlertTriangle, CheckCircle2, Clock, FileDown, Image, Layers, MessageSquare, Sparkles, Tv } from 'lucide-react';
import { useState } from 'react';
import { EPISODE_CATEGORIES, episodeScript, MASTER_VIDEO_SERIES, STATUS_FLOW, useProduction } from '@/entities/episode';
import { useSearchParam } from '@/shared/lib/router';
import { cn } from '@/shared/lib/utils';
import { Badge, Button, CopyButton, PageHeader, Segmented } from '@/shared/ui/primitives';
import { Teleprompter } from '@/widgets/teleprompter';

export function CoursePage() {
  const [lesson, setLesson] = useSearchParam('dars', '1');
  const [category, setCategory] = useState('all');
  const [prompter, setPrompter] = useState(false);
  const production = useProduction();
  const ep = MASTER_VIDEO_SERIES.find((e) => String(e.lessonNumber) === lesson) ?? MASTER_VIDEO_SERIES[0];
  const list = category === 'all' ? MASTER_VIDEO_SERIES : MASTER_VIDEO_SERIES.filter((e) => e.category === category);
  const status = STATUS_FLOW.find((s) => s.id === production.statusOf(ep.lessonNumber))!;

  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Master video kurs"
        description="Tadbirkorlar uchun 10 ta bepul dars: xuk, sahnalar, B-roll, kommentlarga javob va lead magnet — suratga olishga tayyor."
        actions={<>
          <CopyButton text={episodeScript(ep)} label="Ssenariyni nusxalash" size="md" />
          <Button variant="media" icon={Tv} onClick={() => setPrompter(true)}>Teleprompter</Button>
        </>} />

      <div className="mb-4 flex gap-2 overflow-x-auto pb-1">
        {['all', ...EPISODE_CATEGORIES].map((c) => (
          <button key={c} type="button" onClick={() => setCategory(c)}
            className={cn('shrink-0 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors',
              category === c ? 'border-media bg-media-soft text-media' : 'border-line bg-surface text-muted hover:text-ink')}>
            {c === 'all' ? 'Barcha darslar' : c}
          </button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <ol className="space-y-1.5 lg:sticky lg:top-[calc(var(--header-h)+16px)] lg:max-h-[calc(100dvh-var(--header-h)-32px)] lg:overflow-y-auto lg:pr-1">
          {list.map((e) => {
            const active = e.lessonNumber === ep.lessonNumber;
            const st = STATUS_FLOW.find((s) => s.id === production.statusOf(e.lessonNumber))!;
            return (
              <li key={e.lessonNumber}>
                <button type="button" onClick={() => setLesson(String(e.lessonNumber))}
                  className={cn('w-full rounded-2xl border p-3.5 text-left transition-colors',
                    active ? 'border-media/50 bg-surface shadow-card ring-1 ring-media/30' : 'border-transparent hover:border-line hover:bg-surface')}>
                  <div className="flex items-center gap-2 text-xs">
                    <span className={cn('grid size-6 place-items-center rounded-lg font-semibold', active ? 'bg-media text-white dark:text-[#1a0f22]' : 'bg-sunken text-muted')}>{e.lessonNumber}</span>
                    <span className="text-faint">{e.category}</span>
                    <span className="ml-auto flex items-center gap-1 tabular-nums text-faint"><Clock className="size-3" />{e.estimatedDuration}</span>
                  </div>
                  <p className="mt-2 line-clamp-2 text-[13px] font-medium leading-snug">{e.title}</p>
                  <Badge tone={st.tone} className="mt-2">{st.label}</Badge>
                </button>
              </li>
            );
          })}
        </ol>

        <article className="min-w-0 space-y-5">
          <div className="card p-5 sm:p-6">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="media">{ep.lessonNumber}-dars</Badge>
              <Badge>{ep.category}</Badge>
              <Badge><Clock className="size-3" />{ep.estimatedDuration}</Badge>
              {/* Tor ekranlarda holat tanlagichi o‘z ichida aylanadi (sahifa gorizontal toshmaydi) */}
              <div className="no-scrollbar w-full overflow-x-auto sm:ml-auto sm:w-auto">
                <Segmented size="sm" value={status.id} onChange={(v) => production.set(ep.lessonNumber, v)}
                  options={STATUS_FLOW.map((s) => ({ value: s.id, label: s.label.split(' ')[0] }))} />
              </div>
            </div>
            <h2 className="mt-4 text-xl font-semibold leading-snug tracking-tight sm:text-2xl">{ep.title}</h2>
            <div className="mt-4 flex gap-3 rounded-xl bg-media-soft/60 p-4 text-sm">
              <Layers className="mt-0.5 size-4 shrink-0 text-media" />
              <p className="text-muted"><span className="font-medium text-ink">Voronkadagi o‘rni: </span>{ep.funnelRole}</p>
            </div>
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold"><Image className="size-4 text-faint" />Muqova (thumbnail)</span>
                <CopyButton text={ep.thumbnailText} label="Matn" />
              </div>
              <p className="mt-4 rounded-xl bg-[#111214] px-4 py-5 text-center text-lg font-black uppercase leading-tight tracking-tight text-[#ffd84d]">«{ep.thumbnailText}»</p>
              <p className="mt-3 text-sm text-muted">{ep.thumbnailVisualIdea}</p>
            </div>
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold"><Sparkles className="size-4 text-faint" />0–15 soniya xuk</span>
                <CopyButton text={ep.hook0to15s} label="Xuk" />
              </div>
              <p className="mt-4 text-[15px] leading-relaxed">{ep.hook0to15s}</p>
            </div>
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <div className="card border-l-4 border-l-danger p-5">
              <p className="flex items-center gap-2 text-sm font-semibold text-danger"><AlertTriangle className="size-4" />Tadbirkorning og‘rig‘i</p>
              <p className="mt-2 text-sm text-muted">{ep.entrepreneurPainPoint}</p>
            </div>
            <div className="card border-l-4 border-l-ok p-5">
              <p className="flex items-center gap-2 text-sm font-semibold text-ok"><CheckCircle2 className="size-4" />Asosiy xulosa</p>
              <p className="mt-2 text-sm text-muted">{ep.keyTakeaway}</p>
            </div>
          </div>

          <div className="card p-5 sm:p-6">
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold"><Tv className="size-4 text-faint" />Sahnalar ({ep.sections.length})</h3>
            <ol className="relative space-y-5 border-l border-line pl-5">
              {ep.sections.map((s, i) => (
                <li key={i} className="relative">
                  <span className="absolute -left-[27px] top-0.5 grid size-3.5 place-items-center rounded-full border-2 border-media bg-surface" />
                  <div className="flex flex-wrap items-baseline gap-2">
                    <span className="font-mono text-xs text-media">{s.timestamp}</span>
                    <h4 className="text-sm font-semibold">{s.headline}</h4>
                  </div>
                  <p className="mt-1.5 text-sm text-muted">{s.scriptOutline}</p>
                  <p className="mt-2 rounded-lg bg-sunken px-3 py-2 text-xs text-muted"><span className="font-semibold text-ink">B-roll: </span>{s.bRollVisuals}</p>
                </li>
              ))}
            </ol>
          </div>

          <div className="grid gap-5 md:grid-cols-[1.2fr_1fr]">
            <div className="card p-5">
              <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold"><MessageSquare className="size-4 text-faint" />Kommentlarga javob</h3>
              <div className="space-y-3">
                {ep.addressedComments.map((c, i) => (
                  <div key={i} className="rounded-xl bg-sunken p-3.5 text-sm">
                    <p className="font-medium">“{c.question}”</p>
                    <p className="mt-1.5 text-muted">{c.expertAnswer}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="card flex flex-col p-5">
              <h3 className="flex items-center gap-2 text-sm font-semibold"><FileDown className="size-4 text-faint" />Lead magnet</h3>
              <p className="mt-3 font-semibold">{ep.leadMagnet.name}</p>
              <p className="mt-1 text-sm text-muted">{ep.leadMagnet.description}</p>
              <p className="mt-3 flex-1 rounded-xl border border-dashed border-line-strong p-3 text-sm italic">«{ep.leadMagnet.callToAction}»</p>
              <div className="mt-3"><CopyButton text={ep.leadMagnet.callToAction} label="CTA matni" /></div>
            </div>
          </div>
        </article>
      </div>
      {prompter && <Teleprompter episode={ep} onClose={() => setPrompter(false)} />}
    </>
  );
}
