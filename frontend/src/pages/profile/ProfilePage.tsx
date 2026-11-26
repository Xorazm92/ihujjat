/**
 * Profil (bot: 👤 Profil) va maxfiylik (bot: /mydata, /delete_data, /withdraw).
 * Ism, telefon va "o‘zim haqimda" ixtiyoriy; bot bilan bitta yozuv.
 */
import {
  BadgeCheck, Building2, FileText, Fingerprint, Lock, MessageCircle, Save, ShieldAlert, ShieldCheck, ShieldOff, Trash2, UserRound,
} from 'lucide-react';
import { type FormEvent, useEffect, useState } from 'react';
import {
  accountApi, PRIVACY_KIND, REQUEST_STATE, usePrivacy, useProfile, type PersonalProfile, type PrivacyInfo,
} from '@/entities/account';
import { botLink, initialsOf, ROLE_LABELS, useSession } from '@/entities/user';
import { RequireLogin } from '@/features/auth';
import { openLegal } from '@/features/legal';
import { ApiError } from '@/shared/api/http';
import { invalidate, setQueryData } from '@/shared/api/query';
import { cn, formatDate } from '@/shared/lib/utils';
import { useOverlay } from '@/shared/ui/overlay';
import { Badge, Button, CopyButton, ErrorState, Field, Input, PageHeader, Skeleton, Textarea } from '@/shared/ui/primitives';

export function ProfilePage() {
  return (
    <RequireLogin title="Profilingiz" text="Telegram orqali kiring — profil va maxfiylik sozlamalari bot bilan umumiy.">
      <ProfileInner />
    </RequireLogin>
  );
}

const EMPTY: PersonalProfile = { name: '', phone: '', about: '' };

function ProfileInner() {
  const { me } = useSession();
  const { data, error, refetch } = useProfile();
  const { toast } = useOverlay();
  const [form, setForm] = useState<PersonalProfile>(EMPTY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => { if (data) setForm({ ...EMPTY, ...data.profile }); }, [data]);
  const dirty = !!data && (Object.keys(EMPTY) as (keyof PersonalProfile)[]).some((k) => (data.profile[k] ?? '') !== form[k]);

  const save = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErrors({});
    try {
      const res = await accountApi.saveProfile(form);
      setQueryData('profile', res);
      invalidate('me');
      toast({ tone: 'ok', title: 'Profil saqlandi', text: 'Botda ham shu ma’lumot ko‘rinadi.' });
    } catch (err) {
      if (err instanceof ApiError) setErrors(err.fields);
      toast({ tone: 'error', title: (err as Error).message });
    } finally {
      setSaving(false);
    }
  };

  if (error) return <ErrorState error={error} onRetry={refetch} />;
  const initials = initialsOf(me?.display_name || me?.name || '') || '?';

  return (
    <>
      <PageHeader eyebrow="Kabinet" title="Profil va maxfiylik"
        description="Profil ma’lumotlari ixtiyoriy va bot bilan umumiy. Ma’lumotlaringiz ustidan to‘liq nazorat — shu sahifada." />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <div className="space-y-6">
          <section className="card relative overflow-hidden p-6">
            <div aria-hidden className="absolute -right-10 -top-14 size-44 rounded-full bg-brand-soft" />
            <div className="relative flex items-center gap-4">
              <div className="display grid size-16 shrink-0 place-items-center rounded-2xl bg-deep text-2xl font-semibold text-white dark:text-[#0d1f1e]">{initials}</div>
              <div className="min-w-0">
                <p className="display truncate text-2xl font-semibold">{me?.display_name}</p>
                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                  <Badge tone={me?.role === 'user' ? 'neutral' : 'brand'}><BadgeCheck className="size-3" />{ROLE_LABELS[me?.role ?? 'user']}</Badge>
                  <span className="font-mono">ID {me?.id}</span>
                  {me && <CopyButton text={String(me.id)} label="ID" />}
                </div>
              </div>
            </div>
            <p className="relative mt-4 text-xs text-muted">
              Telegram ID hisobni to‘ldirishda kerak bo‘ladi: to‘lovdan keyin uni owner yoki vakolatli adminga yuboring.
            </p>
          </section>

          <form onSubmit={save} className="card space-y-4 p-6" noValidate>
            <div className="flex items-center gap-2"><UserRound className="size-4 text-faint" /><p className="display text-lg font-semibold">Shaxsiy ma’lumotlar</p></div>
            {!data ? <div className="space-y-3"><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-24" /></div> : (
              <>
                <Field label="Ism / F.I.Sh." htmlFor="pf-name" error={errors.name} hint="Saytda va hujjatlar ro‘yxatida shu ism ko‘rinadi.">
                  <Input id="pf-name" value={form.name} maxLength={150} autoComplete="name" placeholder={data.telegram_name}
                    invalid={!!errors.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                </Field>
                <Field label="Telefon raqami" htmlFor="pf-phone" error={errors.phone}>
                  <Input id="pf-phone" value={form.phone} maxLength={40} inputMode="tel" autoComplete="tel" placeholder="+998 90 123 45 67"
                    invalid={!!errors.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </Field>
                <Field label="O‘zingiz haqingizda" htmlFor="pf-about" error={errors.about} aside={<span className="text-xs tabular-nums text-faint">{form.about.length}/500</span>}>
                  <Textarea id="pf-about" rows={3} value={form.about} maxLength={500} placeholder="Masalan: buxgalter, 3 ta MChJ ga xizmat ko‘rsataman"
                    invalid={!!errors.about} onChange={(e) => setForm({ ...form, about: e.target.value.replace(/\n/g, ' ') })} />
                </Field>
                <div className="flex justify-end">
                  <Button type="submit" variant="primary" icon={Save} loading={saving} disabled={!dirty}>Saqlash</Button>
                </div>
              </>
            )}
          </form>
        </div>
        <PrivacyPanel />
      </div>
    </>
  );
}

function PrivacyPanel() {
  const { data, error, refetch } = usePrivacy();
  const { confirm, toast } = useOverlay();
  const [busy, setBusy] = useState<string | null>(null);

  const request = async (kind: 'delete' | 'withdraw') => {
    const ok = await confirm({
      title: kind === 'delete' ? 'Ma’lumotlarni o‘chirishni so‘raysizmi?' : 'Rozilikni qaytarib olasizmi?',
      text: 'Yangi ma’lumotlarga ishlov berish darhol to‘xtatiladi va operatorga murojaat qayd etiladi. Telegramdagi nusxalar darhol o‘chmaydi; balans yo‘qolmaydi.',
      confirm: 'Tasdiqlayman', danger: true,
    });
    if (!ok) return;
    setBusy(kind);
    try {
      const res = await accountApi.privacyRequest(kind);
      setQueryData('privacy', res);
      invalidate('me');
      toast({ tone: 'ok', title: `Murojaat qayd etildi: ${res.request_id}`, text: res.contact ? `Operator: ${res.contact}` : undefined });
    } catch (e) {
      toast({ tone: 'error', title: (e as Error).message });
    } finally {
      setBusy(null);
    }
  };

  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <Skeleton className="h-[520px] rounded-3xl" />;
  return (
    <section className="space-y-6">
      <ConsentCard data={data} />
      <div className="card p-6">
        <div className="flex items-center gap-2"><Fingerprint className="size-4 text-faint" /><p className="display text-lg font-semibold">Siz haqingizda saqlangan ma’lumotlar</p></div>
        <div className="mt-4 grid grid-cols-3 gap-3">
          {[
            [Building2, 'Firmalar', data.counts.companies],
            [FileText, 'Hujjatlar', data.counts.generated_documents],
            [UserRound, 'Profil', data.counts.personal_profiles ? 'Bor' : 'Yo‘q'],
          ].map(([Icon, label, value]) => {
            const I = Icon as typeof Building2;
            return (
              <div key={label as string} className="rounded-2xl bg-sunken p-3.5">
                <I className="size-4 text-faint" />
                <p className="display mt-2 text-2xl font-semibold tabular-nums">{value as string}</p>
                <p className="text-xs text-muted">{label as string}</p>
              </div>
            );
          })}
        </div>
        <p className="mt-4 text-xs leading-relaxed text-muted">
          Yaratilgan hujjatlar va javoblar {data.retention_days} kun saqlanadi, keyin avtomatik tozalanadi. Firmalar va profil — o‘chirish murojaatigacha.
          {data.operator && <> Operator: <b className="text-ink">{data.operator}</b>.</>}
          {data.contact && <> Murojaat: <b className="text-ink">{data.contact}</b>.</>}
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" variant="ghost" icon={Lock} onClick={() => openLegal('privacy')}>Maxfiylik siyosati</Button>
          <Button size="sm" variant="ghost" icon={FileText} onClick={() => openLegal('terms')}>Foydalanish shartlari</Button>
        </div>
        {data.enabled && data.valid && (
          <div className="mt-5 grid gap-2 border-t border-line pt-5 sm:grid-cols-2">
            <Button icon={Trash2} loading={busy === 'delete'} onClick={() => request('delete')}>O‘chirishni so‘rash</Button>
            <Button variant="danger" icon={ShieldOff} loading={busy === 'withdraw'} onClick={() => request('withdraw')}>Rozilikni qaytarish</Button>
          </div>
        )}
      </div>
      {!!data.requests.length && (
        <div className="card p-6">
          <p className="display text-lg font-semibold">Murojaatlarim</p>
          <ul className="mt-3 divide-y divide-line">
            {data.requests.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                <div>
                  <p className="font-medium">{PRIVACY_KIND[r.kind] ?? r.kind}</p>
                  <p className="font-mono text-xs text-faint">{r.id} · {formatDate(r.created_at)}</p>
                </div>
                <Badge tone={r.state === 'done' ? 'ok' : r.state === 'pending' ? 'warn' : 'neutral'}>{REQUEST_STATE[r.state] ?? r.state}</Badge>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

function ConsentCard({ data }: { data: PrivacyInfo }) {
  const ok = !data.enabled || data.valid;
  const Icon = ok ? ShieldCheck : ShieldAlert;
  return (
    <div className={cn('rounded-3xl p-6', ok ? 'bg-ok-soft' : 'bg-danger-soft')}>
      <div className="flex items-start gap-4">
        <span className={cn('grid size-12 shrink-0 place-items-center rounded-2xl bg-surface', ok ? 'text-ok' : 'text-danger')}><Icon className="size-6" /></span>
        <div className="min-w-0">
          <p className={cn('display text-xl font-semibold', ok ? 'text-ok' : 'text-danger')}>
            {!data.enabled ? 'Maxfiylik moduli o‘chirilgan' : data.valid ? 'Rozilik berilgan' : 'Rozilik faol emas'}
          </p>
          <p className="mt-1 text-sm text-ink/80">
            {data.valid && data.accepted_at ? <>Versiya {data.version} · {formatDate(data.accepted_at)} da tasdiqlangan.</>
              : data.withdrawn_at ? <>Rozilik {formatDate(data.withdrawn_at)} da qaytarib olingan. Yangi hujjat yaratish va ma’lumot saqlash to‘xtatilgan.</>
                : data.enabled ? <>Davom etish uchun botda shartlar bilan tanishib, rozilik bering.</> : <>Shartlar faqat ma’lumot uchun ko‘rsatiladi.</>}
          </p>
          {data.enabled && !data.valid && data.bot && (
            <a href={botLink(data.bot)} target="_blank" rel="noreferrer"
              className="mt-3 inline-flex h-10 items-center gap-2 rounded-full bg-[#1a7cab] px-4 text-sm font-semibold text-white hover:opacity-90">
              <MessageCircle className="size-4" />Botda qayta rozilik berish
            </a>
          )}
        </div>
      </div>
    </div>
  );
}
