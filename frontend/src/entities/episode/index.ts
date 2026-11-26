import { useStoredState } from '@/shared/lib/utils';
import { MASTER_VIDEO_SERIES, type MasterVideoEpisode, YOUTUBE_GROWTH_TACTICS } from './model/episodes';

export { MASTER_VIDEO_SERIES, YOUTUBE_GROWTH_TACTICS };
export type { MasterVideoEpisode };

export const EPISODE_CATEGORIES = Array.from(new Set(MASTER_VIDEO_SERIES.map((e) => e.category)));

export function episodeScript(ep: MasterVideoEpisode): string {
  return `FINCO BUXGALTERIYA — ${ep.title}
Dars: ${ep.lessonNumber} | Kategoriya: ${ep.category} | Vaqt: ${ep.estimatedDuration}

MUQOVA (THUMBNAIL):
Matn: "${ep.thumbnailText}"
Vizual kompozitsiya: ${ep.thumbnailVisualIdea}

0–15s VIRUSLI XUK:
${ep.hook0to15s}

TADBIRKORNING ASOSIY OG'RIG'I:
${ep.entrepreneurPainPoint}

ASOSIY XULOSA:
${ep.keyTakeaway}

SSENARIY VA SAHNALAR:
${ep.sections.map((s) => `[${s.timestamp}] ${s.headline}\nMatn: ${s.scriptOutline}\nB-roll / Vizual: ${s.bRollVisuals}\n`).join('\n')}
LEAD MAGNET & CTA:
Material: ${ep.leadMagnet.name}
Tavsif: ${ep.leadMagnet.description}
CTA: ${ep.leadMagnet.callToAction}

KOMMENTLARDAGI SAVOLLAR:
${ep.addressedComments.map((c) => `Savol: ${c.question}\nJavob: ${c.expertAnswer}\n`).join('\n')}`;
}

/* ---------- Ishlab chiqarish holati ---------- */
export type ProductionStatus = 'REJA' | 'SSENARIY' | 'SURATGA_OLISH' | 'MONTAJ' | 'CHOP_ETILDI';

export const STATUS_FLOW: { id: ProductionStatus; label: string; tone: 'neutral' | 'brand' | 'warn' | 'media' | 'ok' }[] = [
  { id: 'REJA', label: 'Rejada', tone: 'neutral' },
  { id: 'SSENARIY', label: 'Ssenariy tayyor', tone: 'brand' },
  { id: 'SURATGA_OLISH', label: 'Suratga olinmoqda', tone: 'warn' },
  { id: 'MONTAJ', label: 'Montaj & B-roll', tone: 'media' },
  { id: 'CHOP_ETILDI', label: 'Chop etildi', tone: 'ok' },
];

const DEFAULT_PROGRESS: Record<number, ProductionStatus> = Object.fromEntries(
  MASTER_VIDEO_SERIES.map((e) => [e.lessonNumber, e.lessonNumber === 1 ? 'SURATGA_OLISH' : e.lessonNumber === 2 ? 'SSENARIY' : 'REJA']),
);

/** Eski kalit (finco_production_progress) bilan mos — avvalgi holat yo‘qolmaydi. */
export function useProduction() {
  const [progress, setProgress] = useStoredState<Record<number, ProductionStatus>>('finco_production_progress', DEFAULT_PROGRESS);
  const statusOf = (n: number): ProductionStatus => progress[n] ?? 'REJA';
  const values = MASTER_VIDEO_SERIES.map((e) => statusOf(e.lessonNumber));
  return {
    statusOf,
    set: (n: number, s: ProductionStatus) => setProgress((p) => ({ ...p, [n]: s })),
    published: values.filter((s) => s === 'CHOP_ETILDI').length,
    inProgress: values.filter((s) => s === 'SURATGA_OLISH' || s === 'MONTAJ').length,
    total: MASTER_VIDEO_SERIES.length,
  };
}

export function productionDossier(statusOf: (n: number) => ProductionStatus): string {
  const label = (s: ProductionStatus) => STATUS_FLOW.find((x) => x.id === s)?.label ?? s;
  let doc = `# FINCO BUXGALTERIYA — 10 TA MASTER VIDEO ISHLAB CHIQARISH DOSYESI\n\n`;
  doc += `Auditoriya: O'zbekiston tadbirkorlari | Kurs modeli: ta'limiy video voronka\n\n---\n\n`;
  for (const ep of MASTER_VIDEO_SERIES) {
    doc += `## Dars #${ep.lessonNumber}: ${ep.title}\n`;
    doc += `Kategoriya: ${ep.category} | Vaqt: ${ep.estimatedDuration} | Holat: ${label(statusOf(ep.lessonNumber))}\n\n`;
    doc += episodeScript(ep).split('\n').slice(2).join('\n');
    doc += `\n\n---\n\n`;
  }
  return doc;
}
