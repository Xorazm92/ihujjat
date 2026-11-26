import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';

export interface Company {
  id?: string; name: string; stir: string; address: string; bank_name: string; account: string;
  mfo: string; oked: string; director: string; position: string; phone: string;
}

export const EMPTY_COMPANY: Company = {
  name: '', stir: '', address: '', bank_name: '', account: '', mfo: '', oked: '', director: '', position: 'Direktor', phone: '',
};

/** Backend (companies.FIELDS) bilan bir xil qoidalar — darhol ko‘rsatish uchun. */
export const COMPANY_FIELDS: { key: keyof Company; label: string; digits?: number; required?: boolean; placeholder: string; wide?: boolean }[] = [
  { key: 'name', label: 'Firma to‘liq nomi', required: true, placeholder: '«INNOVATSIYA SERVIS» MCHJ', wide: true },
  { key: 'stir', label: 'STIR', digits: 9, required: true, placeholder: '308123456' },
  { key: 'oked', label: 'OKED', digits: 5, placeholder: '62010' },
  { key: 'account', label: 'Hisob raqami', digits: 20, placeholder: '20208000100123456789', wide: true },
  { key: 'bank_name', label: 'Bank nomi va filiali', placeholder: 'ATB «Kapitalbank» Chilonzor filiali' },
  { key: 'mfo', label: 'MFO', digits: 5, placeholder: '01036' },
  { key: 'address', label: 'Yuridik manzil', placeholder: 'Toshkent sh., Yunusobod t., 4-mavze, 12-uy', wide: true },
  { key: 'director', label: 'Rahbar F.I.Sh.', placeholder: 'Karimov Rustam Aliyevich' },
  { key: 'position', label: 'Rahbar lavozimi', placeholder: 'Direktor' },
  { key: 'phone', label: 'Telefon', placeholder: '+998 90 123 45 67' },
];

export function validateCompany(c: Company): Record<string, string> {
  const errors: Record<string, string> = {};
  for (const f of COMPANY_FIELDS) {
    const value = String(c[f.key] ?? '').trim();
    if (!value) {
      if (f.required) errors[f.key] = 'Majburiy maydon.';
      continue;
    }
    if (f.digits && !new RegExp(`^\\d{${f.digits}}$`).test(value.replace(/\s/g, ''))) errors[f.key] = `${f.digits} ta raqam kiriting.`;
  }
  return errors;
}

export const companyApi = {
  list: () => http.get<{ companies: Company[] }>('/companies').then((r) => r.companies),
  create: (c: Company) => http.post<{ company: Company }>('/companies', { ...c }).then((r) => r.company),
  update: (id: string, c: Company) => http.put<{ company: Company }>(`/companies/${id}`, { ...c }).then((r) => r.company),
  remove: (id: string) => http.del(`/companies/${id}`),
  parse: (text: string) => http.post<{ company: Partial<Company>; warnings: string[] }>('/requisites/parse', { text }),
};

export const useCompanies = (enabled = true) => useQuery(enabled ? 'companies' : null, companyApi.list);
