/** Rekvizitlar matnini joylab, firma maydonlariga ajratish (soliq.uz, orginfo, xat imzosi). */
import { ClipboardPaste, Wand2 } from 'lucide-react';
import { useState } from 'react';
import { companyApi, type Company } from '@/entities/company';
import { ApiError } from '@/shared/api/http';
import { Button, Textarea } from '@/shared/ui/primitives';

export const REQUISITE_PLACEHOLDER = '«INNOVATSIYA» MCHJ\nSTIR: 308123456\nH/r: 20208000100123456789\nBank: ATB «Kapitalbank»\nMFO: 01036\nManzil: Toshkent sh., Chilonzor t.\nRahbar: Karimov Rustam';

export function RequisiteImport({ onParsed, compact }: { onParsed: (c: Partial<Company>, warnings: string[]) => void; compact?: boolean }) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const run = async () => {
    setBusy(true);
    setError('');
    try {
      const res = await companyApi.parse(text);
      if (!Object.keys(res.company).length) setError('Matndan rekvizit topilmadi. “STIR: …”, “MFO: …” ko‘rinishidagi qatorlar bo‘lsin.');
      else onParsed(res.company, res.warnings);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Xatolik');
    } finally {
      setBusy(false);
    }
  };

  const paste = async () => {
    try {
      setText(await navigator.clipboard.readText());
    } catch {
      setError('Brauzer buferga ruxsat bermadi — Ctrl+V bilan joylang.');
    }
  };

  return (
    <div className="space-y-2">
      <Textarea rows={compact ? 4 : 5} value={text} onChange={(e) => setText(e.target.value)} placeholder={REQUISITE_PLACEHOLDER}
        className="font-mono text-xs" invalid={!!error} aria-label="Rekvizitlar matni" />
      {error && <p className="text-xs text-danger">{error}</p>}
      <div className="flex items-center justify-between gap-2">
        <Button size="sm" variant="ghost" icon={ClipboardPaste} onClick={paste}>Buferdan</Button>
        <Button size="sm" variant="primary" icon={Wand2} loading={busy} disabled={!text.trim()} onClick={run}>Maydonlarga ajratish</Button>
      </div>
    </div>
  );
}
