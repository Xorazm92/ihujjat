/** Katalog — qidiruv natijalari: bo‘lim chiplari, chapda daraxt filtri, kartochkalar to‘ri, saralash. */
import { ChevronLeft, ChevronRight, ChevronDown, FileSearch, LayoutGrid, SlidersHorizontal, X } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useCatalogSearch, useCatalogTree, type CatalogNode } from '@/entities/catalog';
import { DocCard, SECTION_VISUAL, sectionStyle } from '@/entities/catalog/ui';
import { Link, useSearchParam } from '@/shared/lib/router';
import { PUBLIC_ROBOTS, SITE, useSeo } from '@/shared/lib/seo';
import { cn, formatNumber } from '@/shared/lib/utils';
import { motion, Reveal } from '@/shared/ui/motion';
import { EmptyState, ErrorState, Modal, Select, Skeleton } from '@/shared/ui';
import { Container } from '@/widgets/app-shell';

const LIMIT = 24;

function TreeItem({ node, byId, current, onPick, depth = 0 }: {
  node: CatalogNode; byId: Map<string, CatalogNode>; current: string; onPick: (id: string) => void; depth?: number;
}) {
  const open = current === node.id || current.startsWith(node.id + '.');
  const active = current === node.id;
  return (
    <li>
      <button type="button" onClick={() => onPick(active ? (node.parent ?? '') : node.id)}
        className={cn('flex w-full items-center gap-2 rounded-xl py-2 pr-2 text-left text-[13.5px] transition-colors',
          active ? 'bg-ink font-semibold text-canvas' : open ? 'font-semibold text-ink hover:bg-sunken' : 'text-muted hover:bg-sunken hover:text-ink')}
        style={{ paddingLeft: 10 + depth * 14 }}>
        {node.children.length > 0 && <ChevronDown className={cn('size-3.5 shrink-0 transition-transform', !open && '-rotate-90')} />}
        <span className="min-w-0 flex-1 truncate" title={node.title}>{node.title}</span>
        <span className={cn('text-[11px] tabular-nums', active ? 'text-canvas/70' : 'text-faint')}>{node.count}</span>
      </button>
      {open && node.children.length > 0 && (
        <motion.ul initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} className="mt-0.5 space-y-0.5 overflow-hidden">
          {node.children.map((c) => byId.get(c) && <TreeItem key={c} node={byId.get(c)!} byId={byId} current={current} onPick={onPick} depth={depth + 1} />)}
        </motion.ul>
      )}
    </li>
  );
}

export function CatalogPage() {
  const tree = useCatalogTree();
  const [q] = useSearchParam('q');
  const [node, setNode] = useSearchParam('node');
  const [sort, setSort] = useSearchParam('sort');
  const [pageStr, setPage] = useSearchParam('page', '1');
  const [filters, setFilters] = useState(false);
  const page = Math.max(1, Number(pageStr) || 1);
  const result = useCatalogSearch({ q, node, page, limit: LIMIT, sort });
  const current = node ? tree.byId.get(node) : undefined;
  const section = node.split('.')[0];
  const roots = useMemo(() => (tree.data?.roots ?? []).map((r) => tree.byId.get(r)!).filter(Boolean), [tree.data, tree.byId]);
  const pick = (id: string) => { setNode(id); setPage('1'); setFilters(false); };
  // Server (seo.py) bilan bir xil sarlavha/tavsif/kanonik manzil
  const total = tree.data?.total ?? 0;
  useSeo(tree.data ? (current ? {
    title: `${current.title} — ${current.count} ta namuna va shablon | ${SITE}`,
    description: `${current.title}: ${current.count} ta rasmiy shablon. Onlayn to‘ldiring va Word faylini oling.`,
    canonical: `/catalog?node=${current.id}`,
    // server bilan bir xil: 3 tadan kam hujjatli bo‘lim — noindex, follow (thin content)
    robots: q || sort || page > 1 || current.count < 3 ? 'noindex, follow' : PUBLIC_ROBOTS,
  } : {
    title: `Yuridik hujjatlar katalogi — ${total} ta shablon | ${SITE}`,
    description: `${total} ta rasmiy yuridik hujjat shabloni bo‘limlar bo‘yicha: shartnomalar, arizalar, kadrlar hujjatlari, notarial, sud va korporativ hujjatlar.`,
    canonical: '/catalog',
    robots: q || sort || page > 1 ? 'noindex, follow' : PUBLIC_ROBOTS,
  }) : null);
  const crumbs = useMemo(() => {
    const out: CatalogNode[] = [];
    let n = current;
    while (n) { out.unshift(n); n = n.parent ? tree.byId.get(n.parent) : undefined; }
    return out;
  }, [current, tree.byId]);

  const treeList = (
    <ul className="space-y-0.5">
      <li>
        <button type="button" onClick={() => pick('')}
          className={cn('flex w-full items-center justify-between rounded-xl px-2.5 py-2 text-[13.5px]', !node ? 'bg-ink font-semibold text-canvas' : 'text-muted hover:bg-sunken')}>
          Barcha hujjatlar <span className="text-[11px] tabular-nums opacity-70">{tree.data?.total}</span>
        </button>
      </li>
      {roots.map((r) => <TreeItem key={r.id} node={r} byId={tree.byId} current={node} onPick={pick} />)}
    </ul>
  );

  const heading = q ? `«${q}»` : current?.title ?? 'Yuridik hujjatlar katalogi';

  return (
    <>
      {/* Bo‘lim banneri */}
      <section className="band">
        <Container className="py-8 sm:py-10">
          <nav className="flex flex-wrap items-center gap-1.5 text-xs text-muted" aria-label="Yo‘l">
            <Link to="/" className="hover:text-ink">Bosh sahifa</Link><span>/</span>
            <Link to="/catalog" className="hover:text-ink">Katalog</Link>
            {crumbs.map((c) => <span key={c.id} className="flex items-center gap-1.5"><span>/</span><Link to={`/catalog?node=${c.id}`} className="hover:text-ink">{c.title}</Link></span>)}
          </nav>
          <motion.h1 key={heading} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="display mt-3 text-3xl font-semibold sm:text-[44px] sm:leading-tight">
            {heading}
          </motion.h1>
          <p className="mt-2 text-sm text-muted">
            {result.data ? `${formatNumber(result.data.total)} ta natija` : 'Qidirilmoqda…'}{q && current ? ` · ${current.title}` : ''}
          </p>
          <div className="no-scrollbar -mx-4 mt-6 flex gap-2 overflow-x-auto px-4 pb-1">
            <button type="button" onClick={() => pick('')}
              className={cn('flex shrink-0 items-center gap-2 rounded-full border-2 px-4 py-2 text-sm font-medium transition-colors',
                !section ? 'border-ink bg-ink text-canvas' : 'border-line bg-surface hover:border-ink')}>
              <LayoutGrid className="size-4" />Barchasi
            </button>
            {roots.map((r) => {
              const V = SECTION_VISUAL[r.id];
              const on = section === r.id;
              return (
                <button key={r.id} type="button" onClick={() => pick(on ? '' : r.id)} style={sectionStyle(r.id)}
                  className={cn('flex shrink-0 items-center gap-2 rounded-full border-2 px-4 py-2 text-sm font-medium transition-all',
                    on ? 'border-[var(--sec-ink)] bg-[var(--sec)] text-[var(--sec-ink)]' : 'border-line bg-surface hover:border-ink')}>
                  {V && <V.icon className="size-4" />}{V?.label ?? r.title}<span className="text-xs opacity-60">{r.count}</span>
                </button>
              );
            })}
          </div>
        </Container>
      </section>

      <Container className="py-8">
        <div className="grid gap-8 lg:grid-cols-[270px_1fr]">
          <aside className="hidden lg:block">
            <div className="sticky top-[calc(var(--header-h)+16px)] max-h-[calc(100dvh-var(--header-h)-32px)] overflow-y-auto pr-1">
              <p className="eyebrow mb-2 px-2">Toifalar</p>
              {tree.loading ? <div className="space-y-2">{Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="h-8" />)}</div> : treeList}
            </div>
          </aside>

          <section className="min-w-0">
            <div className="mb-5 flex items-center justify-between gap-3">
              <button type="button" onClick={() => setFilters(true)} className="flex h-10 items-center gap-2 rounded-full border-2 border-line px-4 text-sm font-medium hover:border-ink lg:hidden">
                <SlidersHorizontal className="size-4" />Toifalar
              </button>
              {(node || q) ? (
                <div className="hidden flex-wrap gap-2 lg:flex">
                  {current && <button type="button" onClick={() => pick('')} className="flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-xs font-medium hover:bg-line">{current.title}<X className="size-3" /></button>}
                  {q && <Link to={`/catalog${node ? `?node=${node}` : ''}`} className="flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-xs font-medium hover:bg-line">«{q}»<X className="size-3" /></Link>}
                </div>
              ) : <span className="hidden lg:block" />}
              <label className="flex items-center gap-2 text-sm text-muted">
                <span className="hidden sm:inline">Saralash:</span>
                <Select aria-label="Saralash" value={sort} onChange={(e) => { setSort(e.target.value); setPage('1'); }} className="h-10 w-auto rounded-full">
                  <option value="">{q ? 'Eng mos' : 'Nomi bo‘yicha'}</option>
                  <option value="fields">Oddiyroq (kam maydon)</option>
                  <option value="-fields">Batafsil (ko‘p maydon)</option>
                </Select>
              </label>
            </div>

            {result.error ? <ErrorState error={result.error} onRetry={result.refetch} /> : result.loading ? (
              <div className="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">{Array.from({ length: 8 }, (_, i) => <Skeleton key={i} className="aspect-[4/5] rounded-3xl" />)}</div>
            ) : result.data && result.data.items.length === 0 ? (
              <EmptyState icon={FileSearch} title="Hujjat topilmadi" text="Boshqa so‘z bilan qidiring yoki toifa filtrini olib tashlang. Kirill va lotin yozuvi ham qabul qilinadi." />
            ) : (
              <>
              <h2 className="sr-only">Hujjatlar ro‘yxati</h2>
              <div className="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">
                {result.data?.items.map((d, i) => (
                  <Reveal key={d.id} delay={(i % 4) * 0.04} y={14} className="h-full">
                    <DocCard doc={d} sectionTitle={tree.byId.get(d.node)?.title} />
                  </Reveal>
                ))}
              </div>
              </>
            )}

            {result.data && result.data.pages > 1 && (
              <div className="mt-10 flex items-center justify-center gap-2">
                <button type="button" disabled={page <= 1} onClick={() => setPage(String(page - 1))} aria-label="Oldingi"
                  className="grid size-11 place-items-center rounded-full border-2 border-line hover:border-ink disabled:opacity-30"><ChevronLeft className="size-5" /></button>
                {Array.from({ length: result.data.pages }, (_, i) => i + 1)
                  .filter((p) => p === 1 || p === result.data!.pages || Math.abs(p - page) <= 1)
                  .map((p, i, arr) => (
                    <span key={p} className="flex items-center gap-2">
                      {i > 0 && p - arr[i - 1] > 1 && <span className="text-faint">…</span>}
                      <button type="button" onClick={() => setPage(String(p))}
                        className={cn('grid size-11 place-items-center rounded-full text-sm font-semibold', p === page ? 'bg-ink text-canvas' : 'hover:bg-sunken')}>{p}</button>
                    </span>
                  ))}
                <button type="button" disabled={page >= result.data.pages} onClick={() => setPage(String(page + 1))} aria-label="Keyingi"
                  className="grid size-11 place-items-center rounded-full border-2 border-line hover:border-ink disabled:opacity-30"><ChevronRight className="size-5" /></button>
              </div>
            )}
          </section>
        </div>
      </Container>
      <Modal open={filters} onClose={() => setFilters(false)} title="Toifalar">{treeList}</Modal>
    </>
  );
}
