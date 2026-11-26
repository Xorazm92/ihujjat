/** Hujjat qoralamasi: har bir shablon uchun javoblar brauzerda avtomatik saqlanadi. */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { Answers } from '@/entities/template';
import { storage } from '@/shared/lib/utils';

interface Draft { answers: Answers; company_id: string; role: string; saved_at: number }
const key = (id: string) => `ih.draft.${id}`;

export function listDrafts(): { id: string; saved_at: number; filled: number }[] {
  const out: { id: string; saved_at: number; filled: number }[] = [];
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i)!;
      if (!k.startsWith('ih.draft.')) continue;
      const d = storage.get<Draft | null>(k, null);
      if (d) out.push({ id: k.slice(9), saved_at: d.saved_at, filled: Object.values(d.answers).filter((v) => v.trim()).length });
    }
  } catch {
    /* localStorage yopiq */
  }
  return out.sort((a, b) => b.saved_at - a.saved_at);
}

export function clearDraft(id: string) {
  storage.remove(key(id));
}

export function useDraft(templateId: string, defaults: Answers | undefined) {
  const [state, setState] = useState<Draft>({ answers: {}, company_id: '', role: '', saved_at: 0 });
  const [restored, setRestored] = useState(false);
  const ready = useRef(false);

  useEffect(() => {
    if (!defaults) return;
    const saved = storage.get<Draft | null>(key(templateId), null);
    const seeded = storage.get<Answers | null>(`ih.seed.${templateId}`, null);
    if (seeded) storage.remove(`ih.seed.${templateId}`);
    const hasDraft = !!saved && Object.values(saved.answers).some((v) => v.trim());
    setState(seeded ? { answers: seeded, company_id: '', role: '', saved_at: Date.now() }
      : hasDraft ? saved! : { answers: { ...defaults }, company_id: '', role: '', saved_at: 0 });
    setRestored(!seeded && hasDraft);
    ready.current = true;
  }, [templateId, defaults]);

  useEffect(() => {
    if (!ready.current || !state.saved_at) return;
    const t = setTimeout(() => storage.set(key(templateId), state), 400);
    return () => clearTimeout(t);
  }, [state, templateId]);

  const update = useCallback((patch: Partial<Omit<Draft, 'saved_at'>>) =>
    setState((s) => ({ ...s, ...patch, answers: patch.answers ?? s.answers, saved_at: Date.now() })), []);

  /** Funksional birlashtirish — ketma-ket tez o‘zgarishlarda ham qiymat yo‘qolmaydi. */
  const merge = useCallback((patch: Answers) =>
    setState((s) => ({ ...s, answers: { ...s.answers, ...patch }, saved_at: Date.now() })), []);

  const reset = useCallback(() => {
    clearDraft(templateId);
    setState({ answers: { ...(defaults ?? {}) }, company_id: '', role: '', saved_at: 0 });
    setRestored(false);
  }, [templateId, defaults]);

  return { ...state, update, merge, reset, restored, loaded: ready.current };
}

/** Arxivdagi hujjat javoblari bilan yangi hujjat ochish uchun. */
export function seedDraft(templateId: string, answers: Answers) {
  storage.set(`ih.seed.${templateId}`, answers);
}
