/** Modal, toast bildirishnomalari va tasdiqlash oynasi (window.confirm o‘rniga). */
import { AlertTriangle, CheckCircle2, Info, X, XCircle } from 'lucide-react';
import { createContext, type ReactNode, useCallback, useContext, useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { cn } from '../lib/utils';
import { Button, IconButton } from './primitives';

/* ---------- Modal ---------- */
export function Modal({ open, onClose, title, description, children, footer, size = 'md' }: {
  open: boolean; onClose: () => void; title: ReactNode; description?: ReactNode; children?: ReactNode;
  footer?: ReactNode; size?: 'sm' | 'md' | 'lg';
}) {
  const panel = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { onClose(); return; }
      if (e.key !== 'Tab' || !panel.current) return;
      // Fokus oyna ichida aylanadi (WCAG 2.4.3 / 2.1.2)
      const items = [...panel.current.querySelectorAll<HTMLElement>('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')]
        .filter((el) => el.offsetParent !== null);
      if (!items.length) return;
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    window.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    setTimeout(() => panel.current?.querySelector<HTMLElement>('input,textarea,select,button[data-autofocus]')?.focus(), 30);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.body.style.overflow = '';
      prev?.focus?.();
    };
  }, [open, onClose]);
  if (!open) return null;
  const width = { sm: 'max-w-md', md: 'max-w-xl', lg: 'max-w-3xl' }[size];
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:p-6">
      <div className="animate-fade absolute inset-0 bg-black/40 backdrop-blur-[2px]" onClick={onClose} />
      <div ref={panel} role="dialog" aria-modal="true" aria-labelledby={titleId}
        className={cn('animate-in relative flex max-h-[92vh] w-full flex-col rounded-t-3xl border border-line bg-surface shadow-pop sm:rounded-3xl', width)}>
        <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div>
            <h2 id={titleId} className="display text-xl font-semibold">{title}</h2>
            {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
          </div>
          <IconButton icon={X} label="Yopish" onClick={onClose} className="-mr-2 -mt-1" />
        </div>
        <div className="overflow-y-auto px-5 py-5">{children}</div>
        {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-line px-5 py-3.5">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}

/* ---------- Toast + Confirm konteksti ---------- */
type ToastTone = 'ok' | 'error' | 'info';
interface ToastItem { id: number; tone: ToastTone; title: string; text?: string; action?: { label: string; run: () => void } }
interface ConfirmOptions { title: string; text?: string; confirm?: string; danger?: boolean }

interface Ctx {
  toast: (t: Omit<ToastItem, 'id'>) => void;
  confirm: (o: ConfirmOptions) => Promise<boolean>;
}
const OverlayContext = createContext<Ctx | null>(null);

export function OverlayProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [pending, setPending] = useState<(ConfirmOptions & { resolve: (v: boolean) => void }) | null>(null);
  const seq = useRef(0);

  const toast = useCallback((t: Omit<ToastItem, 'id'>) => {
    const id = ++seq.current;
    setToasts((list) => [...list.slice(-3), { ...t, id }]);
    setTimeout(() => setToasts((list) => list.filter((x) => x.id !== id)), t.action ? 7000 : 4200);
  }, []);
  const confirm = useCallback((o: ConfirmOptions) => new Promise<boolean>((resolve) => setPending({ ...o, resolve })), []);
  const close = (value: boolean) => {
    pending?.resolve(value);
    setPending(null);
  };

  const icons = { ok: CheckCircle2, error: XCircle, info: Info };
  const colors = { ok: 'text-ok', error: 'text-danger', info: 'text-brand' };

  return (
    <OverlayContext.Provider value={{ toast, confirm }}>
      {children}
      {createPortal(
        <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-20 z-[60] flex flex-col items-center gap-2 px-4 sm:bottom-6 sm:right-6 sm:left-auto sm:items-end">
          {toasts.map((t) => {
            const Icon = icons[t.tone];
            return (
              <div key={t.id} role={t.tone === 'error' ? 'alert' : 'status'} className="animate-in pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-2xl border border-line bg-surface px-4 py-3 shadow-pop">
                <Icon className={cn('mt-0.5 size-5 shrink-0', colors[t.tone])} />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{t.title}</p>
                  {t.text && <p className="mt-0.5 text-xs text-muted">{t.text}</p>}
                </div>
                {t.action && (
                  <button className="text-xs font-semibold text-brand hover:underline" onClick={() => { t.action!.run(); setToasts((l) => l.filter((x) => x.id !== t.id)); }}>
                    {t.action.label}
                  </button>
                )}
              </div>
            );
          })}
        </div>,
        document.body,
      )}
      <Modal open={!!pending} onClose={() => close(false)} size="sm"
        title={<span className="flex items-center gap-2">{pending?.danger && <AlertTriangle className="size-5 text-danger" />}{pending?.title}</span>}
        footer={<>
          <Button onClick={() => close(false)}>Bekor qilish</Button>
          <Button data-autofocus variant={pending?.danger ? 'danger' : 'primary'} onClick={() => close(true)}>{pending?.confirm ?? 'Tasdiqlash'}</Button>
        </>}>
        {pending?.text && <p className="text-sm text-muted">{pending.text}</p>}
      </Modal>
    </OverlayContext.Provider>
  );
}

export function useOverlay() {
  const ctx = useContext(OverlayContext);
  if (!ctx) throw new Error('OverlayProvider topilmadi');
  return ctx;
}
