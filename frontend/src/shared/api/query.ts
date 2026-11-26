/**
 * Yengil server-holat keshi (react-query g‘oyasi, tashqi kutubxonasiz).
 * Kalit bo‘yicha kesh, takroriy so‘rovlarni birlashtirish va prefiks bo‘yicha bekor qilish.
 */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';

type Entry = { data?: unknown; error?: Error; promise?: Promise<unknown>; at: number };

const cache = new Map<string, Entry>();
const listeners = new Set<() => void>();
let version = 0;

const emit = () => {
  version++;
  listeners.forEach((l) => l());
};

function load<T>(key: string, fn: () => Promise<T>): Promise<T> {
  const entry = cache.get(key);
  if (entry?.promise) return entry.promise as Promise<T>;
  const promise = fn()
    .then((data) => {
      cache.set(key, { data, at: Date.now() });
      emit();
      return data;
    })
    .catch((error: Error) => {
      cache.set(key, { ...cache.get(key), error, promise: undefined, at: Date.now() });
      emit();
      throw error;
    });
  cache.set(key, { ...entry, promise, at: entry?.at ?? 0 });
  return promise;
}

/** Kalit prefiksi bo‘yicha keshni eskirgan deb belgilash: ['companies'] → hamma firma so‘rovlari. */
export function invalidate(...prefixes: string[]) {
  for (const key of [...cache.keys()]) {
    if (prefixes.some((p) => key === p || key.startsWith(p + ':'))) {
      const entry = cache.get(key)!;
      cache.set(key, { data: entry.data, at: 0 });
    }
  }
  emit();
}

/** Kalitlarni keshdan butunlay o‘chirish (chiqishda shaxsiy ma'lumot qolmasligi uchun). */
export function forget(...prefixes: string[]) {
  for (const key of [...cache.keys()]) {
    if (prefixes.some((p) => key === p || key.startsWith(p + ':'))) cache.delete(key);
  }
  emit();
}

export function setQueryData<T>(key: string, data: T) {
  cache.set(key, { data, at: Date.now() });
  emit();
}

interface QueryState<T> {
  data: T | undefined;
  error: Error | undefined;
  loading: boolean;
  refetch: () => Promise<unknown>;
}

export function useQuery<T>(key: string | null, fn: () => Promise<T>, staleMs = 30_000): QueryState<T> {
  useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => version,
  );
  const fnRef = useRef(fn);
  fnRef.current = fn;
  const entry = key ? cache.get(key) : undefined;
  const stale = !entry || Date.now() - entry.at > staleMs;

  useEffect(() => {
    if (key && stale && !cache.get(key)?.promise) load(key, () => fnRef.current()).catch(() => {});
  }, [key, stale]);

  const refetch = useCallback(() => (key ? load(key, () => fnRef.current()) : Promise.resolve()), [key]);
  return {
    data: entry?.data as T | undefined,
    error: entry?.error,
    loading: Boolean(key) && entry?.data === undefined && !entry?.error,
    refetch,
  };
}

/** Yozish amallari uchun: holat + xato, muvaffaqiyatda keshni yangilash. */
export function useMutation<A extends unknown[], R>(fn: (...args: A) => Promise<R>, options: { invalidates?: string[] } = {}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const run = useCallback(
    async (...args: A) => {
      setPending(true);
      setError(null);
      try {
        const result = await fn(...args);
        if (options.invalidates?.length) invalidate(...options.invalidates);
        return result;
      } catch (e) {
        setError(e as Error);
        throw e;
      } finally {
        setPending(false);
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fn, ...(options.invalidates ?? [])],
  );
  return { run, pending, error, reset: () => setError(null) };
}
