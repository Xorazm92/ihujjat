/** Boshqaruv paneli bo‘limlari. Har biri o‘z ma'lumotini yuklaydi va faqat o‘z API’sini chaqiradi. */
import {
  Check, CheckCircle2, Coins, Download, ExternalLink, FileUp, Link2, Megaphone, Plus, RefreshCw, Search, Send, Trash2, Upload,
  UserPlus, X,
} from 'lucide-react';
import { type FormEvent, useMemo, useRef, useState } from 'react';
import {
  adminApi, ARCHIVE_STATE, BROADCAST_STATE, fileToBase64, SPECIAL_STATE, type AdminUser, type LeafNode,
} from '@/entities/admin';
import { ROLE_LABELS } from '@/entities/user';
import { PRIVACY_KIND, REQUEST_STATE } from '@/entities/account';
import { ApiError } from '@/shared/api/http';
import { invalidate, setQueryData, useQuery } from '@/shared/api/query';
import { Link } from '@/shared/lib/router';
import { cn, formatDate, formatNumber, randomKey, useDebounced } from '@/shared/lib/utils';
import { Modal, useOverlay } from '@/shared/ui/overlay';
import {
  Badge, Button, CopyButton, EmptyState, ErrorState, Field, IconButton, Input, Select, Skeleton, Switch, Textarea,
} from '@/shared/ui/primitives';

const userId = (value: string) => (/^\d{1,19}$/.test(value.trim()) ? Number(value.trim()) : null);
const fail = (toast: ReturnType<typeof useOverlay>['toast']) => (e: unknown) => toast({ tone: 'error', title: (e as Error).message });

function Loading() {
  return <div className="card divide-y divide-line">{Array.from({ length: 4 }, (_, i) => <div key={i} className="p-4"><Skeleton className="h-5 w-2/3" /></div>)}</div>;
}

function Name({ id, name }: { id: number; name: string }) {
  return (
    <div className="min-w-0">
      <p className="truncate text-sm font-medium">{name || 'Ism ko‘rsatilmagan'}</p>
      <p className="font-mono text-xs text-faint">{id}</p>
    </div>
  );
}

/* ---------------- Foydalanuvchilar + balans ---------------- */
export function UsersPanel({ canCredit }: { canCredit: boolean }) {
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const query = useDebounced(q.trim(), 250);
  const { data, error, refetch } = useQuery(`admin:users:${query}:${page}`, () => adminApi.users(query, page), 10_000);
  const [credit, setCredit] = useState<AdminUser | 'new' | null>(null);
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-0 flex-1 sm:max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
          <Input value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} placeholder="Ism yoki Telegram ID…" className="pl-9" aria-label="Foydalanuvchi qidirish" />
        </div>
        {canCredit && <Button variant="coin" icon={Coins} onClick={() => setCredit('new')}>Hisob to‘ldirish</Button>}
        {data && <span className="text-xs text-faint">{formatNumber(data.total)} ta foydalanuvchi</span>}
      </div>
      {error ? <ErrorState error={error} onRetry={refetch} /> : !data ? <Loading /> : !data.items.length ? (
        <EmptyState icon={Search} title="Foydalanuvchi topilmadi" text="Foydalanuvchi avval botda /start bosgan yoki saytga kirgan bo‘lishi kerak." />
      ) : (
        <div className="card overflow-hidden">
          <div className="hidden grid-cols-[minmax(0,1.4fr)_110px_90px_90px_150px_auto] gap-4 border-b border-line bg-sunken/60 px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-faint md:grid">
            <span>Foydalanuvchi</span><span className="text-right">Balans</span><span className="text-right">Hujjat</span><span className="text-right">Firma</span><span>Oxirgi hujjat</span><span className="w-24" />
          </div>
          <ul className="divide-y divide-line">
            {data.items.map((u) => (
              <li key={u.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1 px-4 py-3 md:grid-cols-[minmax(0,1.4fr)_110px_90px_90px_150px_auto]">
                <div className="flex min-w-0 items-center gap-2">
                  <Name id={u.id} name={u.name} />
                  {u.role !== 'user' && <Badge tone="brand">{ROLE_LABELS[u.role]}</Badge>}
                </div>
                <span className="text-right text-sm font-semibold tabular-nums text-coin md:order-none">{formatNumber(u.balance)}</span>
                <span className="hidden text-right text-sm tabular-nums md:block">{u.documents}<span className="text-faint"> · {u.free_left} bepul</span></span>
                <span className="hidden text-right text-sm tabular-nums md:block">{u.companies}</span>
                <span className="hidden text-xs text-muted md:block">{u.last_document ? formatDate(u.last_document) : '—'}</span>
                <div className="col-span-2 flex justify-end gap-1 md:col-span-1">
                  <CopyButton text={String(u.id)} label="ID" />
                  {canCredit && <Button size="sm" variant="ghost" icon={Plus} onClick={() => setCredit(u)}>Ucoin</Button>}
                </div>
              </li>
            ))}
          </ul>
          {data.pages > 1 && (
            <div className="flex items-center justify-between border-t border-line px-4 py-3 text-sm">
              <Button size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Oldingi</Button>
              <span className="text-xs text-faint">{page} / {data.pages}</span>
              <Button size="sm" disabled={page >= data.pages} onClick={() => setPage(page + 1)}>Keyingi</Button>
            </div>
          )}
        </div>
      )}
      <CreditModal target={credit} onClose={() => setCredit(null)} onDone={() => { invalidate('admin'); refetch(); }} />
    </div>
  );
}

function CreditModal({ target, onClose, onDone }: { target: AdminUser | 'new' | null; onClose: () => void; onDone: () => void }) {
  const { toast } = useOverlay();
  const [id, setId] = useState('');
  const [amount, setAmount] = useState('');
  const [note, setNote] = useState('');
  const [step, setStep] = useState<'form' | 'review'>('form');
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const key = useRef(randomKey());
  const open = target !== null;
  const knownId = target && target !== 'new' ? target.id : null;
  const resolvedId = knownId ?? userId(id);
  const sum = Number(amount.replace(/\s/g, ''));

  const reset = () => { setId(''); setAmount(''); setNote(''); setStep('form'); setErrors({}); key.current = randomKey(); };
  const close = () => { reset(); onClose(); };
  const review = (e: FormEvent) => {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!resolvedId) errs.user_id = 'Raqamli Telegram ID kiriting.';
    if (!Number.isInteger(sum) || sum <= 0 || sum > 1e9) errs.amount = '1 – 1 000 000 000 oralig‘ida butun son.';
    if (!note.trim() || note.length > 200) errs.note = 'To‘lov izohi yoki tasdiq raqami (1–200 belgi).';
    setErrors(errs);
    if (!Object.keys(errs).length) setStep('review');
  };
  const submit = async () => {
    setBusy(true);
    try {
      const res = await adminApi.credit({ user_id: resolvedId!, amount: sum, note: note.trim(), key: key.current });
      toast({ tone: 'ok', title: `${formatNumber(sum)} Ucoin qo‘shildi`, text: `${res.user_id} · yangi balans ${formatNumber(res.balance)}` });
      onDone();
      close();
    } catch (e) {
      if (e instanceof ApiError) setErrors(e.fields);
      toast({ tone: 'error', title: (e as Error).message });
      setStep('form');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} onClose={close} size="sm" title="Hisobni to‘ldirish"
      description="To‘lovni tekshirgandan keyin Ucoin qo‘shing. 1 Ucoin = 1 so‘m. Takroriy bosish ikki marta yozmaydi."
      footer={step === 'form' ? <><Button onClick={close}>Bekor qilish</Button><Button variant="primary" type="submit" form="credit-form">Davom etish</Button></>
        : <><Button onClick={() => setStep('form')}>Orqaga</Button><Button variant="coin" icon={Check} loading={busy} onClick={submit}>Hisobga qo‘shish</Button></>}>
      {step === 'form' ? (
        <form id="credit-form" onSubmit={review} className="space-y-4" noValidate>
          {knownId ? (
            <div className="rounded-2xl bg-sunken p-3"><Name id={knownId} name={(target as AdminUser).name} /></div>
          ) : (
            <Field label="Telegram ID" htmlFor="cr-id" required error={errors.user_id} hint="Foydalanuvchi profil sahifasida yoki botdagi «Hisobim» bo‘limida ko‘radi.">
              <Input id="cr-id" inputMode="numeric" value={id} onChange={(e) => setId(e.target.value)} invalid={!!errors.user_id} placeholder="123456789" />
            </Field>
          )}
          <Field label="Summa (Ucoin)" htmlFor="cr-amount" required error={errors.amount}>
            <Input id="cr-amount" inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value.replace(/[^\d\s]/g, ''))} invalid={!!errors.amount} placeholder="50 000" />
          </Field>
          <div className="flex flex-wrap gap-1.5">
            {[10000, 25000, 50000, 100000].map((a) => (
              <button key={a} type="button" onClick={() => setAmount(String(a))} className="rounded-full border border-line px-3 py-1 text-xs font-semibold tabular-nums hover:border-coin hover:text-coin">+{formatNumber(a)}</button>
            ))}
          </div>
          <Field label="To‘lov izohi" htmlFor="cr-note" required error={errors.note} hint="Masalan: Click #48213, 19.11 naqd">
            <Input id="cr-note" value={note} maxLength={200} onChange={(e) => setNote(e.target.value)} invalid={!!errors.note} />
          </Field>
        </form>
      ) : (
        <dl className="space-y-3 rounded-2xl bg-coin-soft p-4 text-sm">
          <div className="flex justify-between"><dt className="text-muted">Telegram ID</dt><dd className="font-mono font-semibold">{resolvedId}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Qo‘shiladi</dt><dd className="display text-2xl font-semibold text-coin">{formatNumber(sum)} Ucoin</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-muted">Izoh</dt><dd className="text-right">{note}</dd></div>
        </dl>
      )}
    </Modal>
  );
}

/* ---------------- Shablonlar ---------------- */
export function TemplatesPanel() {
  const { data, error, refetch } = useQuery('admin:templates', adminApi.templates);
  const [wizard, setWizard] = useState(false);
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  return (
    <div className="space-y-5">
      <div className="card flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="display text-xl font-semibold">O‘z shabloningizni qo‘shing</p>
          <p className="mt-1 max-w-xl text-sm text-muted">Word faylda o‘zgaradigan joylarni <code className="rounded bg-sunken px-1">{'{{Maydon nomi}}'}</code> bilan belgilang.
            <code className="ml-1 rounded bg-sunken px-1">{'{{Telefon?}}'}</code> — ixtiyoriy maydon. Shablon darhol saytda ham, botda ham chiqadi.</p>
        </div>
        <div className="flex flex-wrap gap-2 sm:shrink-0">
          <a href={adminApi.sampleUrl} className="inline-flex h-10 items-center gap-2 rounded-full border-2 border-ink/80 px-4 text-sm font-semibold hover:bg-ink hover:text-canvas"><Download className="size-4" />Namuna</a>
          <Button variant="primary" icon={FileUp} onClick={() => setWizard(true)}>Yangi shablon</Button>
        </div>
      </div>
      {!data ? <Loading /> : !data.items.length ? (
        <EmptyState icon={FileUp} title="Hali admin shablon qo‘shilmagan" text="Yuklangan shablonlar shu yerda va katalogdagi tegishli bo‘limda ko‘rinadi." />
      ) : (
        <ul className="card divide-y divide-line">
          {data.items.map((t) => (
            <li key={t.id} className="flex flex-wrap items-center gap-3 px-4 py-3.5">
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{t.title}</p>
                <p className="truncate text-xs text-faint">{t.path} · {t.fields} maydon · muallif {t.author}</p>
              </div>
              <Link to={`/studio/${t.id}`} className="inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold text-brand hover:bg-brand-soft">Studiyada ochish<ExternalLink className="size-3.5" /></Link>
            </li>
          ))}
        </ul>
      )}
      {data && <TemplateWizard open={wizard} nodes={data.nodes} onClose={() => setWizard(false)} onDone={() => { refetch(); invalidate('catalog', 'admin:overview'); }} />}
    </div>
  );
}

function TemplateWizard({ open, nodes, onClose, onDone }: { open: boolean; nodes: LeafNode[]; onClose: () => void; onDone: () => void }) {
  const { toast } = useOverlay();
  const [title, setTitle] = useState('');
  const [node, setNode] = useState('');
  const [nodeQuery, setNodeQuery] = useState('');
  const [file, setFile] = useState<{ name: string; data: string } | null>(null);
  const [fields, setFields] = useState<{ id: string; label: string; optional: boolean }[] | null>(null);
  const [busy, setBusy] = useState<'analyze' | 'publish' | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [created, setCreated] = useState<string | null>(null);
  const filtered = useMemo(() => {
    const q = nodeQuery.trim().toLowerCase();
    return nodes.filter((n) => !q || n.path.toLowerCase().includes(q)).slice(0, 200);
  }, [nodes, nodeQuery]);

  const reset = () => { setTitle(''); setNode(''); setNodeQuery(''); setFile(null); setFields(null); setErrors({}); setCreated(null); };
  const close = () => { reset(); onClose(); };

  const pick = async (f: File | undefined) => {
    if (!f) return;
    setErrors({});
    setFields(null);
    if (!f.name.toLowerCase().endsWith('.docx')) { setErrors({ docx: 'Faqat .docx fayl.' }); return; }
    if (f.size > 5 * 1024 * 1024) { setErrors({ docx: 'Fayl 5 MB dan oshmasin.' }); return; }
    setBusy('analyze');
    try {
      const data = await fileToBase64(f);
      const res = await adminApi.analyze(data);
      setFile({ name: f.name, data });
      setFields(res.fields);
      if (!title) setTitle(f.name.replace(/\.docx$/i, '').replace(/[_-]+/g, ' '));
    } catch (e) {
      setErrors({ docx: (e as Error).message });
    } finally {
      setBusy(null);
    }
  };

  const publish = async () => {
    const errs: Record<string, string> = {};
    if (!title.trim() || title.length > 150) errs.title = '1–150 belgi.';
    if (!node) errs.node = 'Bo‘limni tanlang.';
    if (!file) errs.docx = 'Word faylni tanlang.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy('publish');
    try {
      const res = await adminApi.publish({ title: title.trim(), node, docx: file!.data });
      setCreated(res.id);
      onDone();
      toast({ tone: 'ok', title: 'Shablon e’lon qilindi', text: 'Katalog, qidiruv va botda darhol chiqadi.' });
    } catch (e) {
      if (e instanceof ApiError) setErrors(e.fields);
      toast({ tone: 'error', title: (e as Error).message });
    } finally {
      setBusy(null);
    }
  };

  return (
    <Modal open={open} onClose={close} size="lg" title={created ? 'Shablon qo‘shildi' : 'Yangi shablon'}
      description={created ? undefined : 'Tasdiqlaganingizdan so‘ng barcha foydalanuvchilar uchun e’lon qilinadi.'}
      footer={created ? <><Button onClick={close}>Yopish</Button><Link to={`/studio/${created}`} onClick={close} className="inline-flex h-10 items-center gap-2 rounded-full bg-brand px-4 text-sm font-semibold text-on-brand">Studiyada sinash</Link></>
        : <><Button onClick={close}>Bekor qilish</Button><Button variant="primary" icon={Upload} loading={busy === 'publish'} disabled={!fields} onClick={publish}>E’lon qilish</Button></>}>
      {created ? (
        <div className="flex flex-col items-center py-6 text-center"><CheckCircle2 className="size-12 text-ok" /><p className="mt-3 text-sm text-muted">«{title}» katalogga qo‘shildi.</p></div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          <div className="space-y-4">
            <Field label="Word fayl (.docx, 5 MB gacha)" required error={errors.docx}>
              <label className={cn('flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-4 py-8 text-center transition-colors',
                errors.docx ? 'border-danger' : 'border-line-strong hover:border-brand hover:bg-brand-soft/40')}
                onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); pick(e.dataTransfer.files[0]); }}>
                <input type="file" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document" className="sr-only" onChange={(e) => pick(e.target.files?.[0])} />
                {busy === 'analyze' ? <RefreshCw className="size-6 animate-spin text-faint" /> : <FileUp className="size-6 text-faint" />}
                <span className="mt-2 text-sm font-medium">{file ? file.name : 'Faylni tanlang yoki shu yerga tashlang'}</span>
                <span className="text-xs text-faint">Makrossiz oddiy DOCX</span>
              </label>
            </Field>
            <Field label="Hujjat nomi" htmlFor="tw-title" required error={errors.title}>
              <Input id="tw-title" value={title} maxLength={150} onChange={(e) => setTitle(e.target.value)} invalid={!!errors.title} placeholder="Masalan: Xizmat ko‘rsatish shartnomasi (IT)" />
            </Field>
            <Field label="Katalog bo‘limi" required error={errors.node} hint={node ? nodes.find((n) => n.id === node)?.path : 'Oxirgi (ichki) bo‘limni tanlang'}>
              <Input value={nodeQuery} onChange={(e) => setNodeQuery(e.target.value)} placeholder="Bo‘lim qidirish…" className="mb-2" aria-label="Bo‘lim qidirish" />
              <Select value={node} onChange={(e) => setNode(e.target.value)} invalid={!!errors.node} size={6} className="h-auto py-1" aria-label="Bo‘lim">
                {filtered.map((n) => <option key={n.id} value={n.id}>{n.path}</option>)}
              </Select>
            </Field>
          </div>
          <div className="rounded-2xl bg-sunken p-4">
            <p className="text-sm font-semibold">Topilgan maydonlar {fields && <span className="text-faint">· {fields.length}</span>}</p>
            {!fields ? <p className="mt-2 text-sm text-muted">Fayl tanlangach, undagi {'{{…}}'} belgilar shu yerda ko‘rinadi.</p> : (
              <ol className="mt-3 max-h-[340px] space-y-1.5 overflow-y-auto pr-1 text-sm">
                {fields.map((f, i) => (
                  <li key={f.id} className="flex items-center gap-2 rounded-xl bg-surface px-3 py-2">
                    <span className="w-5 text-xs tabular-nums text-faint">{i + 1}</span>
                    <span className="min-w-0 flex-1 truncate">{f.label}</span>
                    {f.optional && <Badge>ixtiyoriy</Badge>}
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
}

/* ---------------- Ommaviy xabar ---------------- */
export function BroadcastPanel() {
  const { data, error, refetch } = useQuery('admin:broadcasts', adminApi.broadcasts, 5_000);
  const { confirm, toast } = useOverlay();
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const key = useRef(randomKey() + randomKey());

  const send = async () => {
    const body = text.trim();
    if (!body || body.length > 4000 || body.startsWith('/')) return;
    const ok = await confirm({ title: `${formatNumber(data?.recipients ?? 0)} ta foydalanuvchiga yuborilsinmi?`,
      text: 'Xabar bot orqali navbat bilan yuboriladi. Rozilikni qaytarganlarga yuborilmaydi. Bu amalni qaytarib bo‘lmaydi.', confirm: 'Barchaga yuborish' });
    if (!ok) return;
    setBusy(true);
    try {
      const res = await adminApi.broadcast(body, key.current);
      toast({ tone: 'ok', title: 'Navbatga qo‘shildi', text: `${formatNumber(res.recipients)} ta qabul qiluvchi` });
      setText('');
      key.current = randomKey() + randomKey();
      refetch();
    } catch (e) {
      fail(toast)(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <section className="card p-6">
        <p className="display flex items-center gap-2 text-lg font-semibold"><Megaphone className="size-4 text-faint" />Yangi xabar</p>
        <Textarea rows={8} value={text} maxLength={4000} onChange={(e) => setText(e.target.value)} className="mt-4"
          placeholder="Masalan: Katalogga 12 ta yangi mehnat shartnomasi qo‘shildi! Saytda ko‘ring…" aria-label="Xabar matni" />
        <div className="mt-2 flex items-center justify-between text-xs text-faint">
          <span>{data ? `${formatNumber(data.recipients)} ta qabul qiluvchi` : ''}</span><span className="tabular-nums">{text.length}/4000</span>
        </div>
        {text.trim() && (
          <div className="mt-4 rounded-2xl bg-[#d9e7f3] p-4 dark:bg-[#17212b]">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#4a7aa3]">Telegramda shunday ko‘rinadi</p>
            <div className="mt-2 max-w-[90%] whitespace-pre-wrap rounded-2xl rounded-bl-md bg-white px-3.5 py-2.5 text-sm text-[#0f1419] shadow-sm dark:bg-[#182533] dark:text-white">{text}</div>
          </div>
        )}
        <Button variant="primary" icon={Send} loading={busy} disabled={!text.trim() || text.trim().startsWith('/')} onClick={send} className="mt-4 w-full">Barchaga yuborish</Button>
      </section>
      <section className="card p-6">
        <p className="display text-lg font-semibold">So‘nggi yuborishlar</p>
        {error ? <ErrorState error={error} onRetry={refetch} /> : !data ? <Skeleton className="mt-4 h-40" /> : !data.items.length ? (
          <p className="mt-3 text-sm text-muted">Hali xabar yuborilmagan.</p>
        ) : (
          <ul className="mt-3 space-y-3">
            {data.items.map((b) => {
              const sent = b.counts.sent ?? 0;
              return (
                <li key={b.id} className="rounded-2xl border border-line p-4">
                  <p className="line-clamp-2 text-sm">{b.text}</p>
                  <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-sunken"><div className="h-full rounded-full bg-ok transition-all" style={{ width: `${b.total ? (sent / b.total) * 100 : 0}%` }} /></div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {Object.entries(b.counts).map(([k, v]) => <Badge key={k} tone={BROADCAST_STATE[k]?.tone ?? 'neutral'}>{BROADCAST_STATE[k]?.label ?? k}: {v}</Badge>)}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}

/* ---------------- Maxsus kirishlar ---------------- */
export function SpecialPanel() {
  const { data, error, refetch } = useQuery('admin:special', adminApi.special);
  const { toast, confirm } = useOverlay();
  const [id, setId] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const act = async (label: string, run: () => Promise<{ items: unknown }>) => {
    setBusy(label);
    try {
      setQueryData('admin:special', await run());
      invalidate('admin:overview');
    } catch (e) { fail(toast)(e); } finally { setBusy(null); }
  };
  const grant = (e: FormEvent) => {
    e.preventDefault();
    const uid = userId(id);
    if (!uid) { toast({ tone: 'error', title: 'Raqamli Telegram ID kiriting.' }); return; }
    act('grant', () => adminApi.grantSpecial(uid)).then(() => setId(''));
  };
  const decide = async (uid: number, state: 'approved' | 'rejected' | 'revoked') => {
    if (state !== 'approved' && !(await confirm({ title: state === 'revoked' ? 'Ruxsatni bekor qilasizmi?' : 'So‘rovni rad etasizmi?', danger: true, confirm: 'Ha' }))) return;
    act(`${uid}:${state}`, () => adminApi.decideSpecial(uid, state));
  };
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  return (
    <div className="space-y-4">
      <form onSubmit={grant} className="card flex flex-wrap items-end gap-3 p-5">
        <Field label="Telegram ID bo‘yicha darhol ruxsat berish" htmlFor="sp-id">
          <Input id="sp-id" inputMode="numeric" value={id} onChange={(e) => setId(e.target.value)} placeholder="123456789" className="w-56" />
        </Field>
        <Button type="submit" variant="primary" icon={Check} loading={busy === 'grant'}>Ruxsat berish</Button>
      </form>
      {!data ? <Loading /> : !data.items.length ? <EmptyState icon={Check} title="So‘rovlar yo‘q" text="Foydalanuvchilar «Maxsus bo‘lim» sahifasidan yoki botdan so‘rov yuboradi." /> : (
        <ul className="card divide-y divide-line">
          {data.items.map((s) => (
            <li key={s.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
              <div className="min-w-0 flex-1"><Name id={s.id} name={s.name} /></div>
              <Badge tone={SPECIAL_STATE[s.state]?.tone}>{SPECIAL_STATE[s.state]?.label ?? s.state}</Badge>
              <div className="flex gap-1">
                {s.state !== 'approved' && <Button size="sm" variant="primary" icon={Check} loading={busy === `${s.id}:approved`} onClick={() => decide(s.id, 'approved')}>Tasdiqlash</Button>}
                {s.state === 'pending' && <Button size="sm" variant="ghost" icon={X} onClick={() => decide(s.id, 'rejected')}>Rad etish</Button>}
                {s.state === 'approved' && <Button size="sm" variant="ghost" icon={X} onClick={() => decide(s.id, 'revoked')}>Bekor qilish</Button>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/* ---------------- Adminlar (owner) ---------------- */
export function AdminsPanel() {
  const { data, error, refetch } = useQuery('admin:admins', adminApi.admins);
  const { toast, confirm } = useOverlay();
  const [id, setId] = useState('');
  const [busy, setBusy] = useState(false);
  const save = (run: () => Promise<Awaited<ReturnType<typeof adminApi.admins>>>) =>
    run().then((r) => { setQueryData('admin:admins', r); invalidate('admin:overview', 'me'); }).catch(fail(toast));
  const add = async (e: FormEvent) => {
    e.preventDefault();
    const uid = userId(id);
    if (!uid) { toast({ tone: 'error', title: 'Raqamli Telegram ID kiriting.' }); return; }
    if (!(await confirm({ title: `${uid} ni admin qilasizmi?`, text: 'Admin shablon qo‘sha oladi va statistikani ko‘radi. Qo‘shimcha huquqlarni alohida berasiz.', confirm: 'Admin qilish' }))) return;
    setBusy(true);
    await save(() => adminApi.addAdmin(uid));
    setBusy(false);
    setId('');
  };
  const remove = async (uid: number) => {
    if (await confirm({ title: `${uid} admin huquqini olib tashlaysizmi?`, text: 'Barcha qo‘shimcha ruxsatlari ham olib tashlanadi.', danger: true, confirm: 'Olib tashlash' })) save(() => adminApi.removeAdmin(uid));
  };
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  const perms = [
    { key: 'credit' as const, label: 'Balans to‘ldirish' },
    { key: 'broadcast' as const, label: 'Ommaviy xabar' },
    { key: 'special' as const, label: 'Maxsus kirishlar' },
  ];
  return (
    <div className="space-y-4">
      <form onSubmit={add} className="card flex flex-wrap items-end gap-3 p-5">
        <Field label="Yangi admin (Telegram ID)" htmlFor="ad-id" hint="Foydalanuvchi ID’sini profil sahifasidan yoki botdagi /id buyrug‘idan oladi.">
          <Input id="ad-id" inputMode="numeric" value={id} onChange={(e) => setId(e.target.value)} placeholder="123456789" className="w-56" />
        </Field>
        <Button type="submit" variant="primary" icon={UserPlus} loading={busy}>Admin qo‘shish</Button>
      </form>
      {!data ? <Loading /> : (
        <div className="card overflow-hidden">
          <div className="flex items-center gap-3 border-b border-line bg-brand-soft/50 px-4 py-3">
            <Badge tone="brand">Owner</Badge><Name id={data.owner.id ?? 0} name={data.owner.name} /><span className="ml-auto text-xs text-muted">barcha huquqlar</span>
          </div>
          {!data.items.length ? <p className="px-4 py-8 text-center text-sm text-muted">Hozircha admin qo‘shilmagan.</p> : (
            <ul className="divide-y divide-line">
              {data.items.map((a) => (
                <li key={a.id} className="flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3.5">
                  <div className="min-w-[180px] flex-1"><Name id={a.id} name={a.name} /></div>
                  {perms.map((p) => (
                    <label key={p.key} className="flex items-center gap-2 text-xs font-medium text-muted">
                      <Switch checked={a[p.key]} label={p.label} onChange={(v) => save(() => adminApi.setPermissions(a.id, { [p.key]: v }))} />{p.label}
                    </label>
                  ))}
                  <IconButton icon={Trash2} label="Olib tashlash" onClick={() => remove(a.id)} />
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

/* ---------------- Arxiv kanali (owner) ---------------- */
export function ArchivePanel() {
  const { data, error, refetch } = useQuery('admin:archive', adminApi.archive, 10_000);
  const { toast, confirm } = useOverlay();
  const [target, setTarget] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const bind = async (e: FormEvent) => {
    e.preventDefault();
    if (!target.trim()) return;
    setBusy('bind');
    try {
      const { channel } = await adminApi.checkChannel(target.trim());
      if (!(await confirm({ title: `«${channel.title}» ni arxiv kanali qilasizmi?`, text: `ID ${channel.id}. Yangi hujjatlar nusxasi shu kanalga yuboriladi.`, confirm: 'Ulash' }))) return;
      setQueryData('admin:archive', await adminApi.bindChannel(target.trim()));
      invalidate('admin:overview');
      setTarget('');
      toast({ tone: 'ok', title: 'Arxiv kanali ulandi' });
    } catch (err) { fail(toast)(err); } finally { setBusy(null); }
  };
  const retry = async (seq: number, state: string) => {
    if ((state === 'unknown' || state === 'uploading') && !(await confirm({ title: 'Qayta yuklaysizmi?', text: 'Oldingi yuklash tasdiqlanmagan: kanalda shu hujjat bo‘lishi mumkin, qayta urinish nusxa yaratadi.', confirm: 'Qayta yuklash' }))) return;
    setBusy(String(seq));
    try {
      const res = await adminApi.retryArchive(seq);
      setQueryData('admin:archive', res);
      toast({ tone: res.state === 'archived' ? 'ok' : 'error', title: ARCHIVE_STATE[res.state] ?? res.state });
    } catch (err) { fail(toast)(err); } finally { setBusy(null); }
  };
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <Loading />;
  return (
    <div className="space-y-5">
      <div className="grid gap-4 md:grid-cols-2">
        <section className={cn('rounded-3xl p-6', data.channel ? 'bg-ok-soft' : 'bg-warn-soft')}>
          <Link2 className={cn('size-6', data.channel ? 'text-ok' : 'text-warn')} />
          <p className="display mt-3 text-xl font-semibold">{data.channel ? data.channel.title : 'Kanal ulanmagan'}</p>
          <p className="mt-1 text-sm text-ink/75">{data.channel ? `ID ${data.channel.id} · ${formatNumber(data.archived)} ta hujjat arxivlangan` : 'Hujjat nusxalari yopiq Telegram kanalida saqlanadi — zaxira va nazorat uchun.'}</p>
          {!data.telegram && <p className="mt-2 text-xs font-semibold text-danger">Bot tokeni sozlanmagan — kanalga yuborib bo‘lmaydi.</p>}
        </section>
        <form onSubmit={bind} className="card space-y-3 p-6">
          <p className="font-semibold">{data.channel ? 'Kanalni almashtirish' : 'Kanalni ulash'}</p>
          <p className="text-xs text-muted">Botni kanalga admin qiling va «xabar joylash» huquqini bering. So‘ng kanal ID (-100…) yoki @username kiriting.</p>
          <div className="flex gap-2">
            <Input value={target} onChange={(e) => setTarget(e.target.value)} placeholder="-1001234567890 yoki @kanal" aria-label="Kanal" />
            <Button type="submit" variant="primary" loading={busy === 'bind'} disabled={!data.telegram}>Tekshirish</Button>
          </div>
        </form>
      </div>
      <section>
        <p className="display mb-3 text-lg font-semibold">Arxivlanmagan hujjatlar {data.queue.length > 0 && <span className="text-faint">· {data.queue.length}</span>}</p>
        {!data.queue.length ? <EmptyState icon={CheckCircle2} title="Navbat bo‘sh" text="Barcha hujjatlar kanalga yuklangan." /> : (
          <ul className="card divide-y divide-line">
            {data.queue.map((q) => (
              <li key={q.seq} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <span className="font-mono text-xs font-medium text-brand">{q.document_id}</span>
                <span className="min-w-0 flex-1 truncate text-sm">{q.title}</span>
                <Badge tone={q.state === 'failed' ? 'danger' : 'warn'}>{ARCHIVE_STATE[q.state] ?? q.state}</Badge>
                <Button size="sm" icon={RefreshCw} loading={busy === String(q.seq)} disabled={!data.channel || !data.telegram} onClick={() => retry(q.seq, q.state)}>Yuklash</Button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

/* ---------------- Maxfiylik murojaatlari (owner) ---------------- */
export function PrivacyPanel() {
  const { data, error, refetch } = useQuery('admin:privacy', adminApi.privacy);
  const { toast } = useOverlay();
  const resolve = (id: string, state: 'done' | 'rejected' | 'pending') =>
    adminApi.resolvePrivacy(id, state).then((r) => { setQueryData('admin:privacy', r); invalidate('admin:overview'); }).catch(fail(toast));
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return <Loading />;
  return (
    <div className="space-y-4">
      <div className="rounded-2xl bg-sunken px-5 py-4 text-sm text-muted">
        Murojaat bajarilganini avtomatik tasdiqlanmaydi: Telegram, zaxira va eski baza nusxalarini ham tekshirib, so‘ng «Bajarildi» deb belgilang.
      </div>
      {!data.items.length ? <EmptyState icon={CheckCircle2} title="Murojaatlar yo‘q" /> : (
        <ul className="card divide-y divide-line">
          {data.items.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{PRIVACY_KIND[r.kind] ?? r.kind} · {r.name || r.user_id}</p>
                <p className="font-mono text-xs text-faint">{r.id} · ID {r.user_id} · {formatDate(r.created_at)}</p>
              </div>
              <Badge tone={r.state === 'done' ? 'ok' : r.state === 'pending' ? 'warn' : 'neutral'}>{REQUEST_STATE[r.state] ?? r.state}</Badge>
              {r.state === 'pending' ? (
                <div className="flex gap-1">
                  <Button size="sm" variant="primary" icon={Check} onClick={() => resolve(r.id, 'done')}>Bajarildi</Button>
                  <Button size="sm" variant="ghost" icon={X} onClick={() => resolve(r.id, 'rejected')}>Rad etish</Button>
                </div>
              ) : <Button size="sm" variant="ghost" onClick={() => resolve(r.id, 'pending')}>Qayta ochish</Button>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
