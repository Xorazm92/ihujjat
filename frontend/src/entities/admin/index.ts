/** Boshqaruv paneli API. Huquqlar serverda tekshiriladi; UI faqat ruxsat berilgan bo‘limlarni ko‘rsatadi. */
import { http, qs } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import type { Permissions, Role } from '@/entities/user';

export interface Overview {
  permissions: Permissions; telegram: boolean; bot: string; channel: { id: number; title: string } | null;
  stats: {
    users: number; companies: number; profiles: number; documents: number; documents_week: number; revenue: number;
    topups: number; admins: number; custom_templates: number; catalog_total: number; web_sessions: number;
  };
  pending: { special: number; privacy: number; archive: number; broadcast: number };
  daily: { date: string; count: number }[];
  top: { title: string; count: number }[];
}
export interface AdminUser { id: number; name: string; balance: number; free_left: number; documents: number; companies: number; last_document: string | null; role: Role }
export interface Paged<T> { items: T[]; total: number; page: number; pages: number }
export interface AdminEntry { id: number; name: string; credit: boolean; broadcast: boolean; special: boolean }
export interface Admins { owner: { id: number | null; name: string }; items: AdminEntry[] }
export interface CustomTemplateRow { id: string; title: string; node: string; path: string; fields: number; author: number }
export interface LeafNode { id: string; path: string }
export interface Broadcast { id: string; actor: number; text: string; counts: Record<string, number>; total: number }
export interface SpecialEntry { id: number; state: 'pending' | 'approved' | 'rejected' | 'revoked'; name: string }
export interface ArchiveQueueItem { seq: number; document_id: string; state: string; title: string; created_at: string }
export interface ArchiveAdmin { channel: { id: number; title: string } | null; telegram: boolean; archived: number; queue: ArchiveQueueItem[] }
export interface PrivacyAdminItem { id: string; user_id: number; name: string; kind: string; created_at: string; state: string }

export const adminApi = {
  overview: () => http.get<Overview>('/admin/overview'),
  users: (q: string, page: number) => http.get<Paged<AdminUser>>(`/admin/users${qs({ q, page })}`),
  credit: (body: { user_id: number; amount: number; note: string; key: string }) =>
    http.post<{ created: boolean; user_id: number; balance: number }>('/admin/credit', body),
  templates: () => http.get<{ items: CustomTemplateRow[]; nodes: LeafNode[] }>('/admin/templates'),
  analyze: (docx: string) => http.post<{ fields: { id: string; label: string; optional: boolean }[]; excerpt: string }>('/admin/templates/analyze', { docx }),
  publish: (body: { title: string; node: string; docx: string }) => http.post<{ id: string; url: string }>('/admin/templates', body),
  sampleUrl: '/api/admin/templates/sample',
  admins: () => http.get<Admins>('/admin/admins'),
  addAdmin: (user_id: number) => http.post<Admins>('/admin/admins', { user_id }),
  removeAdmin: (id: number) => http.del<Admins>(`/admin/admins/${id}`),
  setPermissions: (id: number, patch: Partial<Pick<AdminEntry, 'credit' | 'broadcast' | 'special'>>) => http.put<Admins>(`/admin/admins/${id}`, patch),
  broadcasts: () => http.get<{ items: Broadcast[]; recipients: number }>('/admin/broadcasts'),
  broadcast: (text: string, key: string) => http.post<{ id: string; recipients: number }>('/admin/broadcasts', { text, key }),
  special: () => http.get<{ items: SpecialEntry[] }>('/admin/special'),
  grantSpecial: (user_id: number) => http.post<{ items: SpecialEntry[] }>('/admin/special', { user_id }),
  decideSpecial: (id: number, state: SpecialEntry['state']) => http.put<{ items: SpecialEntry[] }>(`/admin/special/${id}`, { state }),
  archive: () => http.get<ArchiveAdmin>('/admin/archive'),
  checkChannel: (target: string) => http.post<{ channel: { id: number; title: string } }>('/admin/archive/check', { target }),
  bindChannel: (target: string) => http.post<ArchiveAdmin>('/admin/archive/channel', { target }),
  retryArchive: (seq: number) => http.post<ArchiveAdmin & { state: string }>(`/admin/archive/${seq}/retry`),
  privacy: () => http.get<{ items: PrivacyAdminItem[] }>('/admin/privacy'),
  resolvePrivacy: (id: string, state: 'done' | 'rejected' | 'pending') => http.put<{ items: PrivacyAdminItem[] }>(`/admin/privacy/${id}`, { state }),
};

export const useOverview = () => useQuery('admin:overview', adminApi.overview, 15_000);

export const BROADCAST_STATE: Record<string, { label: string; tone: 'ok' | 'warn' | 'danger' | 'neutral' }> = {
  sent: { label: 'Yuborildi', tone: 'ok' }, pending: { label: 'Navbatda', tone: 'warn' }, sending: { label: 'Yuborilmoqda', tone: 'warn' },
  failed: { label: 'Yuborilmadi', tone: 'danger' }, unknown: { label: 'Noma’lum', tone: 'neutral' }, cancelled: { label: 'Bekor qilindi', tone: 'neutral' },
};
export const SPECIAL_STATE: Record<string, { label: string; tone: 'ok' | 'warn' | 'danger' | 'neutral' }> = {
  pending: { label: 'Kutilmoqda', tone: 'warn' }, approved: { label: 'Ruxsat berilgan', tone: 'ok' },
  rejected: { label: 'Rad etilgan', tone: 'danger' }, revoked: { label: 'Bekor qilingan', tone: 'neutral' },
};
export const ARCHIVE_STATE: Record<string, string> = {
  pending: 'Navbatda', uploading: 'Yuklanmoqda', unknown: 'Natija noma’lum', failed: 'Xato', unconfigured: 'Kanal ulanmagan', archived: 'Arxivlangan',
};

/** Faylni base64 ga (data: prefiksisiz) o‘girish. */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',', 2)[1] ?? '');
    reader.onerror = () => reject(new Error('Faylni o‘qib bo‘lmadi.'));
    reader.readAsDataURL(file);
  });
}
