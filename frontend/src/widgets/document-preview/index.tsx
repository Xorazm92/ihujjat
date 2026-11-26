/** A4 hujjat ko‘rinishi: masshtab, maydonlarni belgilash, bosilganda formadagi maydonga o‘tish, chop etish. */
import { Highlighter, Minus, Plus, Printer } from 'lucide-react';
import { type MouseEvent, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { cn } from '@/shared/lib/utils';
import { IconButton, Spinner } from '@/shared/ui/primitives';

const A4_WIDTH = 794; // 210mm @ 96dpi

export function DocumentPreview({ html, activeField, onFieldClick, updating }: {
  html: string; activeField?: string | null; onFieldClick?: (id: string) => void; updating?: boolean;
}) {
  const frame = useRef<HTMLDivElement>(null);
  const paper = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState(1);
  const [zoom, setZoom] = useState<number | null>(null);
  const [marks, setMarks] = useState(true);
  const scale = zoom ?? fit;

  useLayoutEffect(() => {
    const el = frame.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setFit(Math.min(1.1, Math.max(0.35, (el.clientWidth - 32) / A4_WIDTH))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const root = paper.current;
    if (!root) return;
    root.querySelectorAll('.v.is-active').forEach((n) => n.classList.remove('is-active'));
    if (!activeField) return;
    const nodes = root.querySelectorAll<HTMLElement>(`[data-field="${CSS.escape(activeField)}"]`);
    nodes.forEach((n) => n.classList.add('is-active'));
    nodes[0]?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [activeField, html]);

  const onClick = (e: MouseEvent) => {
    const target = (e.target as HTMLElement).closest<HTMLElement>('[data-field]');
    if (target?.dataset.field) onFieldClick?.(target.dataset.field);
  };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center justify-between gap-2 border-b border-line px-3 py-2">
        <div className="flex items-center gap-2 text-xs text-muted">
          {updating ? <Spinner className="size-3.5" /> : <span className="size-2 rounded-full bg-ok" />}
          {updating ? 'Yangilanmoqda…' : 'Jonli ko‘rinish'}
        </div>
        <div className="flex items-center gap-0.5">
          <IconButton icon={Highlighter} label={marks ? 'Belgilarni yashirish' : 'Maydonlarni belgilash'} active={marks} onClick={() => setMarks((m) => !m)} />
          <IconButton icon={Minus} label="Kichraytirish" onClick={() => setZoom(Math.max(0.35, +(scale - 0.1).toFixed(2)))} />
          <button type="button" onClick={() => setZoom(null)} className="h-9 min-w-14 rounded-full px-2 text-xs font-medium tabular-nums text-muted hover:bg-sunken" title="Sahifaga moslash">
            {Math.round(scale * 100)}%
          </button>
          <IconButton icon={Plus} label="Kattalashtirish" onClick={() => setZoom(Math.min(1.6, +(scale + 0.1).toFixed(2)))} />
          <IconButton icon={Printer} label="Chop etish" onClick={() => window.print()} />
        </div>
      </div>
      <div ref={frame} tabIndex={0} role="region" aria-label="Hujjatning jonli ko‘rinishi" className="min-h-0 flex-1 overflow-auto focus-visible:outline-2 focus-visible:-outline-offset-2 bg-[radial-gradient(circle_at_30%_0%,var(--c-cream),var(--c-sunken))] p-5">
        <div
          ref={paper}
          onClick={onClick}
          className={cn('paper print-area mx-auto rounded-sm shadow-paper transition-opacity', !marks && 'is-clean', updating && 'opacity-80')}
          style={{ width: A4_WIDTH, minHeight: 1123, padding: '76px 76px 76px 94px', zoom: scale }}
          dangerouslySetInnerHTML={{ __html: html }}
        />
      </div>
    </div>
  );
}
