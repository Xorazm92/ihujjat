import { http } from '@/shared/api/http';
import { forget, useQuery } from '@/shared/api/query';
import type { ArchivedDocument } from '@/entities/archive';
import type { Wallet } from '@/entities/wallet';

export type Role = 'owner' | 'admin' | 'user';
export interface Permissions { owner: boolean; admin: boolean; credit: boolean; broadcast: boolean; special: boolean }
export interface Me {
  guest: false; id: number; name: string; display_name: string; is_owner: boolean; wallet: Wallet; companies_count: number;
  documents_count: number; recent: ArchivedDocument[]; demo_topup: boolean; bot: string; auth: 'telegram' | 'local';
  role: Role; permissions: Permissions; consent: boolean; special: boolean; support: string;
}
export interface Guest { guest: true; auth: 'telegram' | 'local' }
export type Session = Me | Guest;

export interface LoginStart { mode: 'telegram' | 'local'; nonce: string; code: string; link: string; bot: string; expires_in: number }

export const authApi = {
  me: () => http.get<Session>('/me'),
  start: () => http.post<LoginStart>('/auth/telegram/start'),
  poll: (nonce: string) => http.get<{ state: 'pending' | 'confirmed' | 'expired'; user: { id: number; name: string } | null }>(`/auth/telegram/poll?nonce=${encodeURIComponent(nonce)}`),
  logout: () => http.post('/auth/logout'),
};

export function useSession() {
  const q = useQuery('me', authApi.me);
  const me = q.data && !q.data.guest ? q.data : undefined;
  return { ...q, me, guest: q.data?.guest === true };
}

/** Eski nom — mavjud komponentlar uchun: faqat kirgan foydalanuvchi ma'lumoti. */
export function useMe() {
  const s = useSession();
  return { ...s, data: s.me };
}

/** Kirish/chiqishdan keyin barcha shaxsiy keshni yangilash. */
export const refreshSession = () => forget('me', 'companies', 'archive', 'wallet', 'profile', 'privacy', 'special', 'admin');

/** Ism bosh harflari (faqat harflar: «Ega (preview)» → «EP»). */
export const initialsOf = (name: string) =>
  name.split(/\s+/).map((w) => w.match(/\p{L}/u)?.[0] ?? '').join('').slice(0, 2).toUpperCase();

export const ROLE_LABELS: Record<Role, string> = { owner: 'Owner', admin: 'Admin', user: 'Foydalanuvchi' };

/** Botni ochish havolasi (masalan, /start — rozilik oynasi uchun). */
export const botLink = (bot: string, start = '') => `https://t.me/${bot}${start ? `?start=${encodeURIComponent(start)}` : ''}`;

/** Istalgan joydan kirish oynasini ochish. */
export const openLogin = (reason?: string) => window.dispatchEvent(new CustomEvent('ih:login', { detail: reason }));
