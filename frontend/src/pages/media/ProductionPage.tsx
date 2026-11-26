import { CheckSquare, Download, Youtube } from 'lucide-react';
import { MASTER_VIDEO_SERIES, productionDossier, STATUS_FLOW, useProduction } from '@/entities/episode';
import { Link } from '@/shared/lib/router';
import { cn, downloadText } from '@/shared/lib/utils';
import { Button, CopyButton, PageHeader, ProgressBar, SectionTitle } from '@/shared/ui/primitives';

const CHECKLIST = [
  ['Muqova matni', 'Maksimal 3–4 so‘z, katta va yuqori kontrastli sariq/oq rang.'],
  ['Dastlabki 15 soniya', 'Salomlashishsiz — darhol asosiy xato yoki savol bilan boshlang.'],
  ['Tavsifda timestamplar', 'SEO uchun barcha bo‘limlarning vaqtini tavsifga yozing.'],
  ['Qadalgan izoh', 'Bepul cheklist havolasi (Telegram bot) va FinCo konsultatsiyasi.'],
  ['3 ta Shorts', 'Dars chiqqan haftada 3 ta xukli Shorts — darsga bog‘langan.'],
  ['48 soatlik CTR nazorati', 'CTR 6% dan past bo‘lsa — sarlavha va muqovani almashtiring.'],
];

export function ProductionPage() {
  const p = useProduction();
  const dossier = () => productionDossier(p.statusOf);
  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Ishlab chiqarish rejasi"
        description="10 ta darsning bosqichlari: ssenariy → suratga olish → montaj → chop etish. Holat brauzerda saqlanadi."
        actions={<>
          <CopyButton text={dossier()} label="Dosyeni nusxalash" size="md" />
          <Button variant="media" icon={Download} onClick={() => downloadText(dossier(), 'FinCo_10_master_video_dosye.md')}>Dosye (.md)</Button>
        </>} />

      <div className="card mb-6 p-5">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div className="text-3xl font-semibold tabular-nums">{p.published}<span className="text-lg text-faint">/{p.total}</span></div>
            <p className="text-sm text-muted">video chop etildi · {p.inProgress} ta jarayonda</p>
          </div>
          <div className="flex flex-wrap gap-3 text-xs text-muted">
            {STATUS_FLOW.map((s) => (
              <span key={s.id} className="flex items-center gap-1.5">
                <span className={cn('size-2 rounded-full', { neutral: 'bg-line-strong', brand: 'bg-brand', warn: 'bg-warn', media: 'bg-media', ok: 'bg-ok' }[s.tone])} />
                {s.label}: {MASTER_VIDEO_SERIES.filter((e) => p.statusOf(e.lessonNumber) === s.id).length}
              </span>
            ))}
          </div>
        </div>
        <ProgressBar label="Chop etilgan darslar ulushi" value={(p.published / p.total) * 100} tone="media" className="mt-4 h-2" />
      </div>

      <SectionTitle icon={CheckSquare}>Darslar</SectionTitle>
      <ul className="card divide-y divide-line">
        {MASTER_VIDEO_SERIES.map((ep) => {
          const current = p.statusOf(ep.lessonNumber);
          const idx = STATUS_FLOW.findIndex((s) => s.id === current);
          return (
            <li key={ep.lessonNumber} className="flex flex-col gap-3 px-4 py-4 lg:flex-row lg:items-center">
              <div className="flex min-w-0 flex-1 items-start gap-3">
                <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-sunken text-sm font-semibold">{ep.lessonNumber}</span>
                <div className="min-w-0">
                  <Link to={`/media/course?dars=${ep.lessonNumber}`} className="text-sm font-medium leading-snug hover:text-media">{ep.title}</Link>
                  <p className="mt-0.5 text-xs text-faint">{ep.category} · {ep.estimatedDuration}</p>
                </div>
              </div>
              <div className="flex gap-1 overflow-x-auto" role="radiogroup" aria-label="Bosqich">
                {STATUS_FLOW.map((s, i) => (
                  <button key={s.id} type="button" role="radio" aria-checked={s.id === current} onClick={() => p.set(ep.lessonNumber, s.id)}
                    className={cn('shrink-0 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors',
                      s.id === current ? 'bg-media text-white dark:text-[#1a0f22]' : i < idx ? 'bg-media-soft text-media' : 'bg-sunken text-faint hover:text-ink')}>
                    {s.label}
                  </button>
                ))}
              </div>
            </li>
          );
        })}
      </ul>

      <div className="mt-8">
        <SectionTitle icon={Youtube}>YouTube’ga yuklashdan oldin</SectionTitle>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {CHECKLIST.map(([t, d], i) => (
            <div key={t} className="card p-4">
              <p className="text-sm font-semibold"><span className="mr-1.5 text-media">{i + 1}.</span>{t}</p>
              <p className="mt-1 text-sm text-muted">{d}</p>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
