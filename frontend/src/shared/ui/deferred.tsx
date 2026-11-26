/**
 * Ekrandan pastdagi og‘ir bo‘limlarni birinchi chizishdan keyin render qilish.
 * Brauzer bo‘sh qolganda (requestIdleCallback) YOKI bo‘lim ko‘rinishga yaqinlashganda — qaysi biri oldin bo‘lsa.
 * Maqsad: mobil qurilmada asosiy oqimni uzoq bloklamaslik (TBT/INP). Mazmun baribir to‘liq chiziladi
 * (idle fallback), shuning uchun qidiruv botlari ham uni ko‘radi.
 */
import { type ReactNode, useEffect, useRef, useState } from 'react';

type IdleWindow = Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number; cancelIdleCallback?: (id: number) => void };

export function Deferred({ children, minHeight = 400 }: { children: ReactNode; minHeight?: number }) {
  const [ready, setReady] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (ready) return;
    const w = window as IdleWindow;
    const show = () => setReady(true);
    const idle = w.requestIdleCallback ? w.requestIdleCallback(show, { timeout: 1500 }) : window.setTimeout(show, 300);
    const io = 'IntersectionObserver' in window
      ? new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) show(); }, { rootMargin: '800px 0px' })
      : null;
    if (io && ref.current) io.observe(ref.current);
    return () => {
      io?.disconnect();
      if (w.cancelIdleCallback) w.cancelIdleCallback(idle); else window.clearTimeout(idle);
    };
  }, [ready]);
  if (ready) return <>{children}</>;
  return <div ref={ref} aria-hidden style={{ minHeight }} />;
}
