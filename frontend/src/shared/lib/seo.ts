/**
 * Sahifa metadata (SPA ichidagi o‘tishlar uchun). Birinchi yuklashda server (ihujjat/interfaces/http/seo.py)
 * aynan shu qiymatlarni HTML'ga yozadi; bu hook keyingi o‘tishlarda <head> ni sinxron saqlaydi.
 * Shaxsiy ma'lumot (ism, hujjat, firma) bu yerga HECH QACHON berilmasin.
 */
import { useEffect } from 'react';

export const SITE = 'iHujjat';
export const PRIVATE_ROBOTS = 'noindex, nofollow';
export const PUBLIC_ROBOTS = 'index, follow, max-image-preview:large, max-snippet:-1';

export interface Seo { title: string; description?: string; robots?: string; canonical?: string | null }

const initialPath = typeof location !== 'undefined' ? location.pathname + location.search : '';

function meta(name: string, content: string) {
  let el = document.head.querySelector<HTMLMetaElement>(`meta[name="${name}"]`);
  if (!el) { el = document.createElement('meta'); el.name = name; document.head.appendChild(el); }
  el.content = content;
}

export function applySeo({ title, description, robots = PUBLIC_ROBOTS, canonical }: Seo) {
  document.title = title;
  if (description) meta('description', description);
  meta('robots', robots);
  let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (canonical === null || robots.startsWith('noindex')) link?.remove();
  else {
    if (!link) { link = document.createElement('link'); link.rel = 'canonical'; document.head.appendChild(link); }
    link.href = new URL(canonical ?? location.pathname, location.origin).href;
  }
  // Server yozgan JSON-LD/OG faqat birinchi URL ga tegishli — boshqa sahifaga o‘tilganda eskirmasin.
  if (location.pathname + location.search !== initialPath) {
    document.head.querySelectorAll('script[type="application/ld+json"], meta[property^="og:"], meta[name^="twitter:"]').forEach((n) => n.remove());
  }
}

export function useSeo(seo: Seo | null) {
  const key = seo ? JSON.stringify(seo) : '';
  useEffect(() => { if (seo) applySeo(seo); }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
}
