/** Katalog vizual komponentlari: bo‘lim ikonkasi/rangi, 3D qog‘oz eskizi, hujjat kartochkasi. */
import { Briefcase, FilePenLine, Gavel, Heart, Landmark, type LucideIcon, Stamp, Users } from 'lucide-react';
import { type CSSProperties, type MouseEvent } from 'react';
import { Link } from '@/shared/lib/router';
import { cn } from '@/shared/lib/utils';
import { Tilt } from '@/shared/ui/motion';
import { useFavorites, type DocumentSummary } from './index';

export const SECTION_VISUAL: Record<string, { icon: LucideIcon; label: string }> = {
  contracts: { icon: Briefcase, label: 'Shartnomalar' },
  applications: { icon: FilePenLine, label: 'Arizalar' },
  personnel: { icon: Users, label: 'Kadrlar' },
  notarial: { icon: Stamp, label: 'Notarial' },
  court: { icon: Gavel, label: 'Sud' },
  corporate: { icon: Landmark, label: 'Korporativ' },
};

export const sectionStyle = (section: string): CSSProperties => ({
  ['--sec' as string]: `var(--sec-${section}, #e9e1d6)`,
  ['--sec-ink' as string]: `var(--sec-${section}-ink, #3a3128)`,
});

/** Mini hujjat qog‘ozi: sarlavha + matn chiziqlari + muhr. Har hujjat uchun barqaror "tasodifiy" shakl. */
export function PaperThumb({ doc, className }: { doc: Pick<DocumentSummary, 'id' | 'original_title' | 'section'>; className?: string }) {
  const seed = Number(doc.id) || 7;
  const lines = Array.from({ length: 9 }, (_, i) => 58 + ((seed * (i + 3) * 37) % 42));
  const heading = doc.original_title.split(/\s+/).slice(0, 3).join(' ');
  const Icon = SECTION_VISUAL[doc.section]?.icon ?? Briefcase;
  return (
    <div className={cn('relative grid place-items-center overflow-hidden bg-[var(--sec)]', className)} style={sectionStyle(doc.section)}>
      <div aria-hidden className="absolute -right-6 -top-6 size-28 rounded-full bg-white/25" />
      <div aria-hidden className="absolute -bottom-10 -left-8 size-32 rounded-full bg-black/5" />
      {/* orqadagi varaq */}
      <div aria-hidden className="absolute h-[78%] w-[52%] translate-x-3 translate-y-1 rotate-[5deg] rounded-[6px] bg-white/70 shadow-md" />
      {/* asosiy varaq */}
      <div className="relative h-[80%] w-[54%] -rotate-[3deg] rounded-[6px] bg-white px-[9%] pt-[10%] shadow-[0_10px_24px_-8px_rgb(0_0_0/.35)] transition-transform duration-500 group-hover:-translate-y-1 group-hover:rotate-0">
        <p className="truncate text-center font-serif text-[9px] font-bold uppercase tracking-wider text-neutral-800">{heading}</p>
        <div className="mx-auto mt-1 h-[2px] w-1/3 rounded bg-[var(--sec-ink)] opacity-60" />
        <div className="mt-2.5 space-y-[5px]">
          {lines.map((w, i) => <div key={i} className="h-[3px] rounded-full bg-neutral-200" style={{ width: `${w}%` }} />)}
        </div>
        <div className="absolute bottom-[9%] right-[10%] grid size-7 place-items-center rounded-full border-2 border-[var(--sec-ink)] text-[var(--sec-ink)] opacity-70">
          <Icon className="size-3.5" />
        </div>
      </div>
    </div>
  );
}

export function FavoriteHeart({ id, className }: { id: string; className?: string }) {
  const fav = useFavorites();
  const on = fav.has(id);
  const toggle = (e: MouseEvent) => { e.preventDefault(); e.stopPropagation(); fav.toggle(id); };
  return (
    <button type="button" onClick={toggle} aria-pressed={on} aria-label={on ? 'Sevimlilardan olish' : 'Sevimlilarga qo‘shish'}
      className={cn('grid size-9 place-items-center rounded-full bg-white/95 text-neutral-700 shadow-md transition-transform hover:scale-110 active:scale-95', className)}>
      <Heart className={cn('size-[18px] transition-colors', on && 'fill-[#e4572e] text-[#e4572e]')} />
    </button>
  );
}

export function DocCard({ doc, sectionTitle }: { doc: DocumentSummary; sectionTitle?: string }) {
  const visual = SECTION_VISUAL[doc.section];
  return (
    <Tilt max={7} scale={1.015} className="h-full">
      <Link to={`/studio/${doc.id}`} className="group flex h-full flex-col overflow-hidden rounded-3xl border border-line bg-surface shadow-card transition-shadow duration-300 hover:shadow-lift">
        <div className="relative">
          <PaperThumb doc={doc} className="aspect-[4/3]" />
          <FavoriteHeart id={doc.id} className="absolute right-3 top-3" />
          {!doc.ready && <span className="absolute left-3 top-3 rounded-full bg-white/95 px-2.5 py-1 text-[11px] font-semibold text-warn shadow">Tayyorlanmoqda</span>}
        </div>
        <div className="flex flex-1 flex-col p-4">
          <h3 className="line-clamp-2 text-[15px] font-medium leading-snug text-ink group-hover:underline group-hover:decoration-1 group-hover:underline-offset-2">{doc.title}</h3>
          <p className="mt-1 line-clamp-1 text-xs text-faint">{sectionTitle ?? visual?.label}</p>
          <div className="mt-auto flex items-center justify-between pt-3 text-xs">
            <span className="font-mono text-faint">№ {doc.id}</span>
            {doc.ready && <span className="rounded-full bg-deep-soft px-2 py-0.5 font-semibold text-deep">{doc.fields_count} maydon</span>}
          </div>
        </div>
      </Link>
    </Tilt>
  );
}
