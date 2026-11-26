import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import type { Wallet } from '@/entities/wallet';
import type { ArchivedDocument } from '@/entities/archive';

export type FieldKind = 'text' | 'digits' | 'date' | 'money' | 'day' | 'choice';
export interface TemplateField {
  id: string; label: string; original_label: string; kind: FieldKind; optional: boolean;
  digits: number | null; choices: string[]; hint: string; group: string;
}
export interface FieldGroup { id: string; title: string; role: string | null }
export interface Role { id: string; title: string; fields: string[] }
export interface Template {
  id: string; title: string; original_title: string; source: string;
  fields: TemplateField[]; groups: FieldGroup[]; roles: Role[]; defaults: Record<string, string>;
  kind: 'standard' | 'special' | 'custom'; issuers: Issuer[];
}
export interface Issuer { id: string; name: string; inn: string; director: string }
export interface Progress { required: number; filled_required: number; total: number; filled: number; percent: number }
export type Answers = Record<string, string>;
export type FieldErrors = Record<string, string>;

export const templateApi = {
  get: (id: string) => http.get<{ template: Template }>(`/templates/${id}`).then((r) => r.template),
  preview: (id: string, answers: Answers, issuer = '') =>
    http.post<{ html: string; progress: Progress; errors: FieldErrors }>(`/templates/${id}/preview`, { answers, issuer }),
  autofill: (id: string, body: { role: string; company_id?: string; text?: string }) =>
    http.post<{ answers: Answers; filled: number; warnings: string[] }>(`/templates/${id}/autofill`, body),
  generate: (id: string, body: {
    answers: Answers; request_key: string; company_id?: string; role?: string; issuer?: string; send_telegram?: boolean;
  }) => http.post<{ document: ArchivedDocument; download_url: string; wallet: Wallet; charge: 'free' | 'paid' | 'special'; telegram: boolean }>(
    `/templates/${id}/generate`, body),
};

export const useTemplate = (id: string | null) =>
  useQuery(id ? `template:${id}` : null, () => templateApi.get(id!), 30 * 60_000);
