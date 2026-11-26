/** Asosiy UI primitivlari. Faqat semantik tokenlar (bg-surface, text-muted …) ishlatiladi. */
import { Check, Copy, Loader2, type LucideIcon } from 'lucide-react';
import {
  cloneElement, forwardRef, isValidElement, useId, useState,
  type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes,
} from 'react';
import { cn, copyText } from '../lib/utils';

/* ---------- Button ---------- */
type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'media' | 'coin';
type Size = 'sm' | 'md' | 'lg';

const variants: Record<Variant, string> = {
  primary: 'bg-brand text-on-brand hover:bg-brand-strong shadow-card hover:shadow-lift hover:-translate-y-px active:translate-y-0',
  secondary: 'bg-surface text-ink border-2 border-ink/80 hover:bg-ink hover:text-canvas',
  ghost: 'text-muted hover:text-ink hover:bg-sunken',
  danger: 'bg-danger text-white hover:opacity-90 dark:text-[#1f0b08]',
  media: 'bg-media text-white hover:opacity-90 shadow-card dark:text-[#1a0f22]',
  coin: 'bg-coin text-white hover:opacity-90 shadow-card dark:text-[#1f1503]',
};
const sizes: Record<Size, string> = {
  sm: 'h-8 px-3.5 text-xs gap-1.5 rounded-full',
  md: 'h-10 px-4.5 text-sm gap-2 rounded-full',
  lg: 'h-12 px-6 text-[15px] gap-2 rounded-full',
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  icon?: LucideIcon;
  loading?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = 'secondary', size = 'md', icon: Icon, loading, className, children, disabled, ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      disabled={disabled || loading}
      className={cn(
        'inline-flex shrink-0 items-center justify-center font-semibold whitespace-nowrap transition-all duration-200 disabled:opacity-50 disabled:hover:translate-y-0',
        variants[variant], sizes[size], className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin" /> : Icon ? <Icon className="size-4" /> : null}
      {children}
    </button>
  );
});

export function IconButton({ icon: Icon, label, className, active, ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { icon: LucideIcon; label: string; active?: boolean }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cn('inline-flex size-10 shrink-0 items-center justify-center rounded-full text-muted transition-colors hover:bg-sunken hover:text-ink disabled:opacity-40',
        active && 'bg-sunken text-ink', className)}
      {...rest}
    >
      <Icon className="size-[18px]" />
    </button>
  );
}

export function CopyButton({ text, label = 'Nusxalash', size = 'sm', variant = 'secondary' }:
  { text: string; label?: string; size?: Size; variant?: Variant }) {
  const [done, setDone] = useState(false);
  return (
    <Button size={size} variant={variant} icon={done ? Check : Copy}
      onClick={async () => { if (await copyText(text)) { setDone(true); setTimeout(() => setDone(false), 1600); } }}>
      {done ? 'Nusxalandi' : label}
    </Button>
  );
}

/* ---------- Form ---------- */
const control = 'w-full rounded-2xl border bg-surface text-sm text-ink placeholder:text-faint transition-colors focus:outline-none focus:ring-2 focus:ring-brand/25 focus:border-brand disabled:opacity-60';

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }>(
  function Input({ className, invalid, ...rest }, ref) {
    return <input ref={ref} className={cn(control, 'h-10 px-3', invalid ? 'border-danger' : 'border-line', className)} {...rest} />;
  },
);

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement> & { invalid?: boolean }>(
  function Textarea({ className, invalid, ...rest }, ref) {
    return <textarea ref={ref} className={cn(control, 'px-3 py-2.5 leading-relaxed', invalid ? 'border-danger' : 'border-line', className)} {...rest} />;
  },
);

export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement> & { invalid?: boolean }>(
  function Select({ className, invalid, children, ...rest }, ref) {
    return (
      <select ref={ref} className={cn(control, 'h-10 px-3 pr-8', invalid ? 'border-danger' : 'border-line', className)} {...rest}>
        {children}
      </select>
    );
  },
);

/**
 * Forma maydoni: label ↔ boshqaruv elementi avtomatik bog‘lanadi (htmlFor berilmasa ham), xato/izoh matni
 * `aria-describedby` orqali o‘qiladi, xatoda `aria-invalid` (WCAG 1.3.1, 3.3.1, 4.1.2).
 */
export function Field({ label, hint, error, required, htmlFor, children, aside }: {
  label: ReactNode; hint?: ReactNode; error?: string; required?: boolean; htmlFor?: string; children: ReactNode; aside?: ReactNode;
}) {
  const auto = useId();
  const note = error || hint;
  const noteId = `fld${auto}-note`;
  let controlId = htmlFor;
  let control: ReactNode = children;
  // Faqat haqiqiy forma elementlari avtomatik bog‘lanadi (masalan, fayl tashlash <label> i emas)
  if (isValidElement<Record<string, unknown>>(children) && FORM_CONTROLS.has(children.type)) {
    const own = children.props.id as string | undefined;
    controlId = htmlFor ?? own ?? `fld${auto}`;
    const extra: Record<string, unknown> = {};
    if (own === undefined) extra.id = controlId;
    if (note) extra['aria-describedby'] = [children.props['aria-describedby'], noteId].filter(Boolean).join(' ');
    if (error) extra['aria-invalid'] = true;
    if (Object.keys(extra).length) control = cloneElement(children, extra);
  }
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={controlId} className="text-[13px] font-medium text-ink">
          {label}
          {required && <span className="ml-0.5 text-danger" aria-hidden>*</span>}
          {required && <span className="sr-only"> (majburiy)</span>}
        </label>
        {aside}
      </div>
      {control}
      {error ? <p id={noteId} className="text-xs text-danger">{error}</p> : hint ? <p id={noteId} className="text-xs text-faint">{hint}</p> : null}
    </div>
  );
}

const FORM_CONTROLS = new Set<unknown>(['input', 'select', 'textarea', Input, Textarea, Select]);

export function Switch({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)}
      className={cn('relative h-6 w-11 shrink-0 rounded-full transition-colors', checked ? 'bg-brand' : 'bg-line-strong')}>
      <span className={cn('absolute top-0.5 size-5 rounded-full bg-white shadow transition-all', checked ? 'left-[22px]' : 'left-0.5')} />
    </button>
  );
}

export function Segmented<T extends string>({ value, onChange, options, size = 'md' }: {
  value: T; onChange: (v: T) => void; options: { value: T; label: ReactNode }[]; size?: 'sm' | 'md';
}) {
  return (
    <div className="inline-flex rounded-full border border-line bg-sunken p-1">
      {options.map((o) => (
        <button key={o.value} type="button" onClick={() => onChange(o.value)}
          className={cn('rounded-full font-medium transition-all', size === 'sm' ? 'px-2.5 py-1 text-xs' : 'px-3 py-1.5 text-sm',
            value === o.value ? 'bg-surface text-ink shadow-card' : 'text-muted hover:text-ink')}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

/* ---------- Ko‘rsatkichlar ---------- */
type Tone = 'neutral' | 'brand' | 'deep' | 'ok' | 'warn' | 'danger' | 'coin' | 'media';
const tones: Record<Tone, string> = {
  neutral: 'bg-sunken text-muted',
  brand: 'bg-brand-soft text-brand',
  deep: 'bg-deep-soft text-deep',
  ok: 'bg-ok-soft text-ok',
  warn: 'bg-warn-soft text-warn',
  danger: 'bg-danger-soft text-danger',
  coin: 'bg-coin-soft text-coin',
  media: 'bg-media-soft text-media',
};

export function Badge({ tone = 'neutral', children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  return <span className={cn('inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold', tones[tone], className)}>{children}</span>;
}

/** label — ekran o‘quvchi uchun nom (WCAG 4.1.2: progressbar nomlangan bo‘lishi shart). */
export function ProgressBar({ value, tone = 'brand', className, label }: { value: number; tone?: 'brand' | 'ok' | 'media'; className?: string; label: string }) {
  const color = { brand: 'bg-brand', ok: 'bg-ok', media: 'bg-media' }[tone];
  return (
    <div className={cn('h-1.5 overflow-hidden rounded-full bg-sunken', className)} role="progressbar" aria-label={label} aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100}>
      <div className={cn('h-full rounded-full transition-all duration-500', color)} style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
    </div>
  );
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn('size-5 animate-spin text-faint', className)} />;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('animate-pulse rounded-lg bg-sunken', className)} />;
}

/** level: odatda 'h2' (sahifa H1 dan keyin); sahifaning asosiy mazmuni bo‘lsa 'h1' (404, kirish talab qilinadi). */
export function EmptyState({ icon: Icon, title, text, action, level = 'h2' }: {
  icon: LucideIcon; title: string; text?: string; action?: ReactNode; level?: 'h1' | 'h2' | 'h3';
}) {
  const Heading = level;
  return (
    <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-line-strong px-6 py-14 text-center">
      <div className="mb-4 grid size-12 place-items-center rounded-2xl bg-sunken text-faint"><Icon className="size-6" /></div>
      <Heading className="font-semibold text-ink">{title}</Heading>
      {text && <p className="mt-1 max-w-sm text-sm text-muted">{text}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="rounded-2xl border border-danger/30 bg-danger-soft px-5 py-4 text-sm text-danger">
      <p className="font-medium">{error.message}</p>
      {onRetry && <button className="mt-2 text-xs font-semibold underline" onClick={onRetry}>Qayta urinish</button>}
    </div>
  );
}

export function PageHeader({ eyebrow, title, description, actions }: {
  eyebrow?: ReactNode; title: ReactNode; description?: ReactNode; actions?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {eyebrow && <div className="eyebrow mb-1.5">{eyebrow}</div>}
        <h1 className="display text-3xl font-semibold text-ink sm:text-[40px] sm:leading-[1.1]">{title}</h1>
        {description && <p className="mt-1.5 max-w-2xl text-sm text-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function Stat({ label, value, hint, icon: Icon, tone = 'brand' }: {
  label: string; value: ReactNode; hint?: ReactNode; icon: LucideIcon; tone?: Tone;
}) {
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted">{label}</span>
        <span className={cn('grid size-9 place-items-center rounded-full', tones[tone])}><Icon className="size-4" /></span>
      </div>
      <div className="display mt-3 text-3xl font-semibold tabular-nums">{value}</div>
      {hint && <div className="mt-0.5 text-xs text-faint">{hint}</div>}
    </div>
  );
}

export function SectionTitle({ icon: Icon, children, aside }: { icon?: LucideIcon; children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="display flex items-center gap-2 text-xl font-semibold text-ink">
        {Icon && <Icon className="size-4 text-faint" />}
        {children}
      </h2>
      {aside}
    </div>
  );
}
