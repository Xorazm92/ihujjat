/** Maxfiylik siyosati va foydalanish shartlari — botdagi rozilik beriladigan aynan o‘sha versiya. */
import { useEffect, useState } from 'react';
import { http } from '@/shared/api/http';
import { useQuery } from '@/shared/api/query';
import { Modal } from '@/shared/ui/overlay';
import { ErrorState, Skeleton } from '@/shared/ui/primitives';

export type LegalKind = 'privacy' | 'terms';
const TITLES: Record<LegalKind, string> = { privacy: 'Maxfiylik siyosati', terms: 'Foydalanish shartlari' };

const fetchLegal = (kind: LegalKind) => http.get<{ kind: string; text: string; version?: string }>(`/legal/${kind}`);

export const openLegal = (kind: LegalKind) => window.dispatchEvent(new CustomEvent('ih:legal', { detail: kind }));

function LegalBody({ kind }: { kind: LegalKind }) {
  const { data, error, refetch } = useQuery(`legal:${kind}`, () => fetchLegal(kind), 10 * 60_000);
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <div className="space-y-2">{Array.from({ length: 8 }, (_, i) => <Skeleton key={i} className="h-4" />)}</div>;
  const [head, ...rest] = data.text.split('\n\n');
  return (
    <article className="space-y-3 text-sm leading-relaxed">
      <p className="whitespace-pre-line text-xs text-faint">{head}</p>
      {rest.join('\n\n').split('\n').filter(Boolean).map((line, i) => {
        const m = /^(\d+)\.\s*(.*)$/.exec(line);
        return m ? (
          <p key={i} className="flex gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-sunken text-xs font-semibold">{m[1]}</span><span>{m[2]}</span></p>
        ) : <p key={i}>{line.replace(/^#+\s*/, '')}</p>;
      })}
    </article>
  );
}

/** Global oyna: `openLegal('privacy')` istalgan joydan. */
export function LegalHost() {
  const [kind, setKind] = useState<LegalKind | null>(null);
  useEffect(() => {
    const on = (e: Event) => setKind((e as CustomEvent<LegalKind>).detail);
    window.addEventListener('ih:legal', on);
    return () => window.removeEventListener('ih:legal', on);
  }, []);
  return (
    <Modal open={!!kind} onClose={() => setKind(null)} size="lg" title={kind ? TITLES[kind] : ''}>
      {kind && <LegalBody kind={kind} />}
    </Modal>
  );
}
