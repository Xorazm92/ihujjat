/** Shaxsiy kabinet: profil, maxfiylik (rozilik va murojaatlar), maxsus bo‘lim. Bot bilan umumiy. */
import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import type { Role } from '@/entities/user';

export interface PersonalProfile { name: string; phone: string; about: string }
export interface ProfileInfo { telegram_id: number; telegram_name: string; role: Role; profile: PersonalProfile }

export interface PrivacyRequest { id: string; kind: 'delete' | 'withdraw'; created_at: string; state: string }
export interface PrivacyInfo {
  enabled: boolean; valid: boolean; version: string; accepted_at: string | null; withdrawn_at: string | null;
  contact: string; operator: string; retention_days: number; bot: string;
  counts: { companies: number; generated_documents: number; personal_profiles: number };
  requests: PrivacyRequest[];
}

export interface SpecialTemplate { id: string; title: string; kind: string }
export interface SpecialInfo { allowed: boolean; state: 'none' | 'pending' | 'approved' | 'rejected' | 'revoked'; documents: number; templates: SpecialTemplate[] }

export const accountApi = {
  profile: () => http.get<ProfileInfo>('/profile'),
  saveProfile: (p: PersonalProfile) => http.put<ProfileInfo>('/profile', { ...p }),
  privacy: () => http.get<PrivacyInfo>('/privacy'),
  privacyRequest: (kind: 'delete' | 'withdraw') => http.post<PrivacyInfo & { request_id: string }>('/privacy/requests', { kind }),
  special: () => http.get<SpecialInfo>('/special'),
  requestSpecial: () => http.post<SpecialInfo>('/special/request'),
};

export const useProfile = (enabled = true) => useQuery(enabled ? 'profile' : null, accountApi.profile);
export const usePrivacy = (enabled = true) => useQuery(enabled ? 'privacy' : null, accountApi.privacy);
export const useSpecial = (enabled = true) => useQuery(enabled ? 'special' : null, accountApi.special);

export const PRIVACY_KIND: Record<string, string> = { delete: 'Ma’lumotlarni o‘chirish', withdraw: 'Rozilikni qaytarish' };
export const REQUEST_STATE: Record<string, string> = { pending: 'Ko‘rib chiqilmoqda', done: 'Bajarildi', rejected: 'Rad etildi' };
