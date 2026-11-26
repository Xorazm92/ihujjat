import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import type { Answers } from '@/entities/template';

export interface ArchivedDocument {
  seq: number; document_id: string; title: string; template_id: string; filename: string; created_at: string;
  archived?: boolean;
  /** false — hujjat yaratilgan, lekin to‘lov hisobdan o‘tmagan (texnik uzilish). Yuklashdan oldin to‘lanadi. */
  paid?: boolean;
}
export interface ArchivedDetail extends ArchivedDocument { answers: Answers; firm: { company_id?: string; role?: string } }

export const archiveApi = {
  list: () => http.get<{ documents: ArchivedDocument[] }>('/archive').then((r) => r.documents),
  detail: (seq: number) => http.get<{ document: ArchivedDetail }>(`/archive/${seq}`).then((r) => r.document),
  downloadUrl: (seq: number) => `/api/archive/${seq}/download`,
  sendToTelegram: (seq: number) => http.post<{ sent: boolean }>(`/archive/${seq}/telegram`),
  /** To‘lanmagan hujjat uchun bir martalik to‘lov; takroriy chaqiruv qayta yechmaydi. */
  pay: (seq: number) => http.post<{ paid: boolean }>(`/archive/${seq}/pay`),
};

export const useArchive = () => useQuery('archive', archiveApi.list);

export function download(seq: number) {
  const a = Object.assign(document.createElement('a'), { href: archiveApi.downloadUrl(seq) });
  document.body.appendChild(a);
  a.click();
  a.remove();
}

/** Arxivdagi template_id dan studiya manzili (maxsus: sp_r_3 → sp_r + ijrochi 3). */
export function studioTarget(templateId: string): { id: string; issuer: string } {
  const m = /^(sp_[ro])_(\d+)$/.exec(templateId);
  return m ? { id: m[1], issuer: m[2] } : { id: templateId, issuer: '' };
}
