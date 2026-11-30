import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';

export interface Wallet {
  balance: number; free_left: number; free_total?: number; available: number; price: number; next_cost: number; can_generate: boolean;
}
export interface LedgerEntry { kind: string; amount: number; note: string; created_at: string; document_seq?: number | null }
export interface WalletInfo { wallet: Wallet; ledger: LedgerEntry[]; amounts: number[]; demo_topup: boolean; bot: string }

export const walletApi = {
  info: () => http.get<WalletInfo>('/wallet'),
  topup: (amount: number) => http.post<{ message: string; wallet: Wallet }>('/wallet/topup', { amount }),
};

/** enabled=false: so‘rov yuborilmaydi (masalan, mehmon yoki yopiq oyna — keraksiz 401 bo‘lmasin). */
export const useWalletInfo = (enabled = true) => useQuery(enabled ? 'wallet' : null, walletApi.info);

export const LEDGER_LABELS: Record<string, string> = {
  topup: 'Hisob to‘ldirildi',
  paid_word: 'Word hujjat',
  free_word: 'Bepul Word hujjat',
  special_word: 'Maxsus hujjat',
};
