import { http, qs } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import { useStoredState } from '@/shared/lib/utils';

export interface CatalogNode { id: string; title: string; parent: string | null; children: string[]; count: number }
export interface DocumentSummary {
  id: string; title: string; original_title: string; node: string; section: string;
  source: string; fields_count: number; ready: boolean;
}
export interface CatalogTree { nodes: CatalogNode[]; roots: string[]; total: number; featured: string[] }
export interface SearchResult { items: DocumentSummary[]; total: number; page: number; pages: number }

export const catalogApi = {
  tree: () => http.get<CatalogTree>('/catalog/tree'),
  search: (p: { q?: string; node?: string; page?: number; limit?: number; sort?: string }) =>
    http.get<SearchResult>(`/catalog/documents${qs(p)}`),
  document: (id: string) => http.get<{ document: DocumentSummary }>(`/catalog/documents/${id}`).then((r) => r.document),
};

export function useCatalogTree() {
  const q = useQuery('catalog:tree', catalogApi.tree, 10 * 60_000);
  const byId = new Map((q.data?.nodes ?? []).map((n) => [n.id, n]));
  return { ...q, byId };
}

export const useCatalogSearch = (p: { q?: string; node?: string; page?: number; limit?: number; sort?: string }) =>
  useQuery(`catalog:search:${JSON.stringify(p)}`, () => catalogApi.search(p), 5 * 60_000);

export const useDocument = (id: string | null) =>
  useQuery(id ? `catalog:doc:${id}` : null, () => catalogApi.document(id!), 10 * 60_000);

/** Bo‘lim nomlari va ikonka kalitlari (UI uchun) */
export const SECTION_META: Record<string, { short: string; tone: string }> = {
  contracts: { short: 'Shartnomalar', tone: 'brand' },
  applications: { short: 'Arizalar', tone: 'ok' },
  personnel: { short: 'Kadrlar', tone: 'media' },
  notarial: { short: 'Notarial', tone: 'coin' },
  court: { short: 'Sud', tone: 'danger' },
  corporate: { short: 'Korporativ', tone: 'warn' },
};

/* ---------- Sevimlilar va oxirgi ochilganlar (brauzerda) ---------- */
export function useFavorites() {
  const [ids, setIds] = useStoredState<string[]>('ih.favorites', []);
  return {
    ids,
    has: (id: string) => ids.includes(id),
    toggle: (id: string) => setIds((list) => (list.includes(id) ? list.filter((x) => x !== id) : [id, ...list].slice(0, 50))),
  };
}

export interface RecentDoc { id: string; title: string; at: number }

export function useRecent() {
  const [items, setItems] = useStoredState<RecentDoc[]>('ih.recent.v2', []);
  return {
    items,
    push: (id: string, title: string) =>
      setItems((list) => [{ id, title, at: Date.now() }, ...list.filter((x) => x.id !== id)].slice(0, 12)),
  };
}
