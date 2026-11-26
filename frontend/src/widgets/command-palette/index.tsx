/** Ctrl+K buyruqlar palitrasi: hujjat qidirish, bo‘limlarga o‘tish, mavzuni almashtirish. */
import { ArrowRight, CornerDownLeft, FileText, Moon, Search } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { canSee, NAVIGATION } from '@/shared/config/navigation';
import { useSession } from '@/entities/user';
import { useCatalogSearch, useRecent } from '@/entities/catalog';
import { navigate } from '@/shared/lib/router';
import { cn, useDebounced } from '@/shared/lib/utils';
import { Spinner } from '@/shared/ui/primitives';

interface Item { id: string; title: string; subtitle?: string; icon: typeof FileText; run: () => void; group: string }

export function CommandPalette({ open, onClose, onToggleTheme }: { open: boolean; onClose: () => void; onToggleTheme: () => void }) {
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const debounced = useDebounced(query.trim(), 180);
  const recent = useRecent();
  const search = useCatalogSearch({ q: debounced, limit: 8 });
  const showDocs = debounced.length >= 2;

  useEffect(() => {
    if (open) {
      setQuery('');
      setIndex(0);
      setTimeout(() => input.current?.focus(), 10);
    }
  }, [open]);

  const { me } = useSession();
  const access = { loggedIn: !!me, admin: !!me?.permissions?.admin };
  const items = useMemo<Item[]>(() => {
    const q = query.trim().toLowerCase();
    const go = (to: string) => () => { navigate(to); onClose(); };
    const nav: Item[] = NAVIGATION.flatMap((g) => g.items.filter((it) => canSee(it, access)).map((it) => ({
      id: 'nav' + it.to, title: it.label, subtitle: g.title, icon: it.icon, run: go(it.to), group: 'Bo‘limlar',
      _k: `${it.label} ${it.keywords ?? ''}`.toLowerCase(),
    }))).filter((it) => !q || it._k.includes(q));
    const actions: Item[] = [{ id: 'theme', title: 'Mavzuni almashtirish', subtitle: 'Yorug‘ / qorong‘i', icon: Moon, group: 'Amallar', run: () => { onToggleTheme(); onClose(); } }]
      .filter((a) => !q || 'mavzu tema theme dark qorong‘i yorug‘'.includes(q) || a.title.toLowerCase().includes(q));
    const docs: Item[] = showDocs
      ? (search.data?.items ?? []).map((d) => ({ id: 'doc' + d.id, title: d.title, subtitle: `№ ${d.id}`, icon: FileText, group: 'Hujjatlar', run: go(`/studio/${d.id}`) }))
      : recent.items.slice(0, 5).map((d) => ({ id: 'rec' + d.id, title: d.title, subtitle: `№ ${d.id} · oxirgi ochilgan`, icon: FileText, group: 'Oxirgilar', run: go(`/studio/${d.id}`) }));
    return [...docs, ...nav, ...actions];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query, showDocs, search.data, recent.items, onClose, onToggleTheme, access.loggedIn, access.admin]);

  useEffect(() => setIndex(0), [debounced]);
  useEffect(() => {
    list.current?.querySelector(`[data-index="${index}"]`)?.scrollIntoView({ block: 'nearest' });
  }, [index]);

  if (!open) return null;
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setIndex((i) => Math.min(items.length - 1, i + 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setIndex((i) => Math.max(0, i - 1)); }
    else if (e.key === 'Enter') { e.preventDefault(); items[index]?.run(); }
    else if (e.key === 'Escape') onClose();
  };

  let lastGroup = '';
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-start justify-center px-3 pt-[12vh]" onKeyDown={onKey}>
      <div className="animate-fade absolute inset-0 bg-black/40 backdrop-blur-[2px]" onClick={onClose} />
      <div role="dialog" aria-label="Qidiruv" className="animate-in relative w-full max-w-xl overflow-hidden rounded-2xl border border-line bg-surface shadow-pop">
        <div className="flex items-center gap-3 border-b border-line px-4">
          <Search className="size-5 text-faint" />
          <input ref={input} value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Masalan: ijara, oldi-sotdi, ishonchnoma, 2703…"
            className="h-14 flex-1 bg-transparent text-[15px] outline-none placeholder:text-faint" aria-label="Qidiruv so‘zi" />
          {showDocs && search.loading && <Spinner className="size-4" />}
          <span className="kbd">Esc</span>
        </div>
        <div ref={list} className="max-h-[52vh] overflow-y-auto p-2">
          {items.length === 0 && <p className="px-3 py-10 text-center text-sm text-muted">Hech narsa topilmadi.</p>}
          {items.map((it, i) => {
            const header = it.group !== lastGroup ? (lastGroup = it.group) : null;
            const Icon = it.icon;
            return (
              <div key={it.id}>
                {header && <div className="eyebrow px-3 pb-1 pt-3">{header}</div>}
                <button type="button" data-index={i} onMouseMove={() => setIndex(i)} onClick={it.run}
                  className={cn('flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left', i === index ? 'bg-sunken' : '')}>
                  <Icon className="size-4 shrink-0 text-faint" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm">{it.title}</span>
                    {it.subtitle && <span className="block truncate text-xs text-faint">{it.subtitle}</span>}
                  </span>
                  {i === index ? <CornerDownLeft className="size-4 text-faint" /> : <ArrowRight className="size-4 text-transparent" />}
                </button>
              </div>
            );
          })}
        </div>
        <div className="flex items-center gap-4 border-t border-line px-4 py-2 text-[11px] text-faint">
          <span><span className="kbd">↑</span> <span className="kbd">↓</span> tanlash</span>
          <span><span className="kbd">Enter</span> ochish</span>
        </div>
      </div>
    </div>,
    document.body,
  );
}
