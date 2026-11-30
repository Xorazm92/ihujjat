/**
 * Hujjat studiyasi: chapda forma (tez to‘ldirish + maydonlar), o‘ngda jonli A4 ko‘rinish.
 * Qoralama avtomatik saqlanadi; Ctrl+Enter — Word yaratish.
 */
import {
  ArrowLeft, CheckCircle2, ChevronDown, Download, ExternalLink, FileDown, Heart, KeyRound, LogIn, RotateCcw, Send, ShieldAlert, Wand2,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { archiveApi, download } from '@/entities/archive';
import { useCatalogTree, useDocument, useFavorites, useRecent } from '@/entities/catalog';
import { templateApi, useTemplate, type Answers, type FieldErrors, type Progress } from '@/entities/template';
import { botLink, openLogin, useSession } from '@/entities/user';
import { AutofillPanel } from '@/features/company-autofill';
import { useDraft } from '@/features/document-draft';
import { TopupModal } from '@/features/wallet-topup';
import { ApiError } from '@/shared/api/http';
import { invalidate } from '@/shared/api/query';
import { Link, navigate } from '@/shared/lib/router';
import { PRIVATE_ROBOTS, PUBLIC_ROBOTS, SITE, useSeo } from '@/shared/lib/seo';
import { cn, formatNumber, modKey, randomKey, relativeDay, useDebounced, useHotkey, useMediaQuery, useStoredState } from '@/shared/lib/utils';
import { Modal, useOverlay } from '@/shared/ui/overlay';
import { Badge, Button, EmptyState, ErrorState, Field, Segmented, Select, Skeleton, Switch } from '@/shared/ui/primitives';
import { Container } from '@/widgets/app-shell';
import { DocumentPreview } from '@/widgets/document-preview';
import { fieldDomId, TemplateForm } from '@/widgets/template-form';
import { FREE_DOCUMENTS } from '@/shared/lib/pricing';

interface Generated { seq: number; document_id: string; title: string; filename: string; telegram: boolean }

export function StudioPage({ id }: { id: string }) {
  const { data: template, error, refetch } = useTemplate(id);
  const { data: summary } = useDocument(id);
  const { byId } = useCatalogTree();
  const { me, guest } = useSession();
  const favorites = useFavorites();
  const recent = useRecent();
  const { toast, confirm } = useOverlay();
  const desktop = useMediaQuery('(min-width: 1024px)');

  useSeo(template ? {
    title: `${template.title} — namuna va Word | ${SITE}`,
    description: `${template.title} namunasi: ${template.fields.length} ta maydonni onlayn to‘ldiring, jonli ko‘rinishda tekshiring va tayyor Word (.docx) faylini yuklab oling.`,
    canonical: `/studio/${template.id}`,
    robots: template.kind === 'special' ? PRIVATE_ROBOTS : PUBLIC_ROBOTS,
  } : null);
  const draft = useDraft(id, template?.defaults);
  const { answers } = draft;
  const [html, setHtml] = useState('');
  const [errors, setErrors] = useState<FieldErrors>({});
  const [progress, setProgress] = useState<Progress | null>(null);
  const [updating, setUpdating] = useState(false);
  const [touched, setTouched] = useState<Set<string>>(new Set());
  const [submitted, setSubmitted] = useState(false);
  const [active, setActive] = useState<string | null>(null);
  const [view, setView] = useState<'form' | 'preview'>('form');
  const [quickOpen, setQuickOpen] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<Generated | null>(null);
  const [topup, setTopup] = useState(false);
  const requestKey = useRef(randomKey());
  const previewSeq = useRef(0);
  const [issuer, setIssuer] = useStoredState(`ih.issuer.${id}`, '');
  const [sendTelegram, setSendTelegram] = useStoredState('ih.sendTelegram', true);
  const special = template?.kind === 'special';
  const telegramUser = !!me && me.auth === 'telegram';

  useEffect(() => {
    if (template) recent.push(id, template.title);
    setTouched(new Set());
    setSubmitted(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [template?.id]);

  // Jonli ko‘rinish (debounce + eskirgan javoblarni tashlab yuborish)
  const debounced = useDebounced(answers, 250);
  useEffect(() => {
    if (!template || !draft.loaded) return;
    const seq = ++previewSeq.current;
    setUpdating(true);
    templateApi.preview(id, debounced, issuer)
      .then((res) => {
        if (seq !== previewSeq.current) return;
        setHtml(res.html);
        setErrors(res.errors);
        setProgress(res.progress);
      })
      .catch((e) => seq === previewSeq.current && toast({ tone: 'error', title: (e as Error).message }))
      .finally(() => seq === previewSeq.current && setUpdating(false));
  }, [id, template, debounced, issuer, draft.loaded, toast]);

  const { merge, update: updateDraft } = draft;
  const change = useCallback((fid: string, value: string) => {
    requestKey.current = randomKey();
    setTouched((t) => (t.has(fid) ? t : new Set(t).add(fid)));
    merge({ [fid]: value });
  }, [merge]);

  const applyAnswers = useCallback((patch: Answers) => {
    requestKey.current = randomKey();
    setTouched((t) => new Set([...t, ...Object.keys(patch)]));
    merge(patch);
  }, [merge]);
  const selectParty = useCallback((company_id: string, role: string) => updateDraft({ company_id, role }), [updateDraft]);

  const focusField = useCallback((fid: string) => {
    setActive(fid);
    if (!desktop) setView('form');
    setTimeout(() => {
      const el = document.getElementById(fieldDomId(fid));
      el?.scrollIntoView({ block: 'center', behavior: 'smooth' });
      el?.focus({ preventScroll: true });
    }, desktop ? 0 : 60);
  }, [desktop]);

  const generate = async () => {
    if (!template || generating) return;
    if (guest) {
      openLogin(`Word faylni olish uchun Telegram orqali kiring. Dastlabki ${FREE_DOCUMENTS} ta hujjat bepul, to‘ldirganlaringiz saqlanib qoladi.`);
      return;
    }
    setSubmitted(true);
    if (special && !issuer) {
      setErrors((e) => ({ ...e, issuer: 'Ijrochi firmani tanlang.' }));
      document.getElementById('studio-issuer')?.focus();
      toast({ tone: 'error', title: 'Ijrochi firmani tanlang' });
      return;
    }
    setGenerating(true);
    try {
      const res = await templateApi.generate(id, {
        answers, request_key: requestKey.current, company_id: draft.company_id, role: draft.role,
        issuer: special ? issuer : undefined, send_telegram: telegramUser && sendTelegram,
      });
      invalidate('archive', 'me', 'wallet', 'special');
      setResult({ ...res.document, telegram: res.telegram });
      download(res.document.seq);
      requestKey.current = randomKey();
    } catch (e) {
      if (e instanceof ApiError && e.status === 422 && Object.keys(e.fields).length) {
        setErrors(e.fields);
        const first = template.fields.find((f) => e.fields[f.id]);
        toast({ tone: 'error', title: e.message, text: first ? `Birinchisi: ${first.label}` : undefined });
        if (first) focusField(first.id);
      } else if (e instanceof ApiError && e.status === 401) {
        openLogin('Sessiya tugagan. Qayta kiring — to‘ldirganlaringiz saqlangan.');
      } else if (e instanceof ApiError && e.code === 'consent_required') {
        toast({ tone: 'error', title: 'Rozilik faol emas', text: e.message,
          action: me?.bot ? { label: 'Botni ochish', run: () => window.open(botLink(me.bot), '_blank', 'noopener') } : undefined });
      } else if (e instanceof ApiError && e.status === 402) {
        toast({ tone: 'error', title: 'Hisobda mablag‘ yetarli emas', text: e.message, action: { label: 'To‘ldirish', run: () => setTopup(true) } });
      } else {
        toast({ tone: 'error', title: (e as Error).message });
      }
    } finally {
      setGenerating(false);
    }
  };
  useHotkey('mod+enter', (e) => { e.preventDefault(); generate(); }, !!template);

  const reset = async () => {
    if (await confirm({ title: 'Formani tozalash?', text: 'Barcha kiritilgan qiymatlar o‘chiriladi. Bu qoralamaga ham tegishli.', confirm: 'Tozalash', danger: true })) {
      draft.reset();
      setTouched(new Set());
      setSubmitted(false);
    }
  };

  const showErrorsFor = useCallback((fid: string) => submitted || touched.has(fid), [submitted, touched]);
  const visibleErrors = useMemo(() => Object.keys(errors).filter(showErrorsFor).length, [errors, showErrorsFor]);
  const section = summary ? byId.get(summary.node) : undefined;
  const wallet = me?.wallet;

  if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
    return (
      <Container className="py-12">
        <div className="mx-auto max-w-xl">
          {error.status === 401 ? (
            <EmptyState level="h1" icon={LogIn} title="Kirish talab qilinadi" text={error.message}
              action={<Button variant="primary" icon={LogIn} onClick={() => openLogin()}>Telegram orqali kirish</Button>} />
          ) : (
            <EmptyState level="h1" icon={KeyRound} title="Ruxsat kerak" text={error.message}
              action={<Button variant="primary" onClick={() => navigate('/special')}>Maxsus bo‘limga o‘tish</Button>} />
          )}
        </div>
      </Container>
    );
  }
  if (error) return <Container className="py-10"><ErrorState error={error} onRetry={refetch} /></Container>;
  if (!template) return <StudioSkeleton />;

  const quickFill = template.roles.length > 0 && (
    <div className="card overflow-hidden">
      <button type="button" onClick={() => setQuickOpen((v) => !v)} className="flex w-full items-center justify-between px-5 py-4 text-left">
        <span className="flex items-center gap-3">
          <span className="grid size-9 place-items-center rounded-full bg-deep-soft text-deep"><Wand2 className="size-4" /></span>
          <span><span className="block text-sm font-semibold">Tez to‘ldirish</span><span className="block text-xs text-muted">Firmadan yoki rekvizit matnidan</span></span>
        </span>
        <ChevronDown className={cn('size-4 text-faint transition-transform', quickOpen && 'rotate-180')} />
      </button>
      {quickOpen && (
        <div className="border-t border-line px-5 pb-5 pt-4">
          <AutofillPanel templateId={id} roles={template.roles} companyId={draft.company_id} role={draft.role}
            onSelect={selectParty} onApply={applyAnswers} />
        </div>
      )}
    </div>
  );

  const issuerCard = special && (
    <div className="card p-5">
      <Field label="Ijrochi firma" htmlFor="studio-issuer" required error={showErrorsFor('issuer') || submitted ? errors.issuer : undefined}
        hint={issuer ? template.issuers.find((i) => i.id === issuer)?.director : 'Shartnoma qaysi firma nomidan tuziladi'}>
        <Select id="studio-issuer" value={issuer} invalid={submitted && !issuer}
          onChange={(e) => { setIssuer(e.target.value); setErrors(({ issuer: _drop, ...rest }) => rest); requestKey.current = randomKey(); }}>
          <option value="">Ijrochini tanlang…</option>
          {template.issuers.map((i) => <option key={i.id} value={i.id}>{i.name}{i.inn ? ` · STIR ${i.inn}` : ''}</option>)}
        </Select>
      </Field>
    </div>
  );

  const formPane = (
    <div className="card">
      <div className="flex items-center justify-between px-5 pb-1 pt-4">
        <p className="display text-lg font-semibold">Hujjat maydonlari</p>
        <span className="text-xs tabular-nums text-faint">{progress ? `${progress.filled}/${progress.total}` : ''}</span>
      </div>
      <TemplateForm template={template} answers={answers} errors={errors} showErrorsFor={showErrorsFor}
        activeField={active} onChange={change} onFocusField={setActive} />
    </div>
  );

  const previewPane = (
    <div className="card flex h-full min-h-0 flex-col overflow-hidden">
      <DocumentPreview html={html} activeField={active} onFieldClick={focusField} updating={updating} />
    </div>
  );

  const pct = progress?.percent ?? 0;
  const buyBox = (
    <div className="card relative overflow-hidden p-5 sm:p-6">
      <div aria-hidden className="pointer-events-none absolute -right-16 -top-16 size-48 rounded-full bg-brand-soft" />
      <div className="relative">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-faint">Narxi</p>
            <p className="display text-3xl font-semibold">{special ? 'Bepul' : wallet ? (wallet.free_left > 0 ? 'Bepul' : `${formatNumber(wallet.price)} Ucoin`) : 'Bepul'}</p>
            <p className="text-xs text-muted">{special ? 'Maxsus bo‘lim — ruxsat berilgan hamkorlar uchun' : wallet ? (wallet.free_left > 0 ? `${wallet.free_left} ta bepul hujjat qoldi` : `Balans: ${formatNumber(wallet.balance)} Ucoin`) : `Dastlabki ${FREE_DOCUMENTS} ta hujjat — kirgandan keyin`}</p>
          </div>
          {/* progress halqasi */}
          <div className="relative grid size-16 shrink-0 place-items-center">
            <svg viewBox="0 0 36 36" className="absolute inset-0 -rotate-90">
              <circle cx="18" cy="18" r="15.5" fill="none" strokeWidth="3.5" className="stroke-sunken" />
              <circle cx="18" cy="18" r="15.5" fill="none" strokeWidth="3.5" strokeLinecap="round"
                className={cn('transition-all duration-700', pct === 100 ? 'stroke-ok' : 'stroke-brand')}
                strokeDasharray={`${(pct / 100) * 97.4} 97.4`} />
            </svg>
            <span className="text-sm font-semibold tabular-nums">{pct}%</span>
          </div>
        </div>
        <p className="mt-3 text-xs text-muted">
          Majburiy maydonlar: <span className="font-semibold text-ink">{progress ? `${progress.filled_required}/${progress.required}` : '—'}</span>
          {visibleErrors > 0 && <span className="ml-2 font-semibold text-danger">· {visibleErrors} ta xato</span>}
        </p>
        <Button variant="primary" size="lg" icon={FileDown} loading={generating} onClick={generate} className="shine mt-4 w-full" title={`${modKey}+Enter`}>
          {guest ? 'Kirish va Word yaratish' : 'Word yaratish va yuklab olish'}
        </Button>
        {guest && <p className="mt-2 text-center text-xs text-faint">To‘ldirish va ko‘rish — kirishsiz. Faylni olish uchun Telegram orqali kiring.</p>}
        {telegramUser && (
          <label className="mt-3 flex cursor-pointer items-center justify-between gap-3 rounded-2xl bg-sunken px-4 py-2.5 text-xs">
            <span className="flex items-center gap-2 font-medium"><Send className="size-3.5 text-[#1a7cab]" />Telegramga ham yuborish</span>
            <Switch checked={sendTelegram} onChange={setSendTelegram} label="Telegramga ham yuborish" />
          </label>
        )}
        {me && !me.consent && (
          <p className="mt-3 flex items-start gap-2 rounded-2xl bg-danger-soft px-4 py-2.5 text-xs text-danger">
            <ShieldAlert className="mt-px size-4 shrink-0" />Maxfiylik roziligi faol emas — yangi hujjat yaratish uchun botda /start bosib, shartlarga rozilik bering.
          </p>
        )}
        <div className="mt-3 flex items-center justify-center gap-1">
          <button type="button" onClick={() => favorites.toggle(id)} className="flex items-center gap-1.5 rounded-full px-3 py-2 text-xs font-medium text-muted hover:bg-sunken hover:text-ink">
            <Heart className={cn('size-4', favorites.has(id) && 'fill-brand text-brand')} />{favorites.has(id) ? 'Sevimlida' : 'Sevimliga'}
          </button>
          <button type="button" onClick={reset} className="flex items-center gap-1.5 rounded-full px-3 py-2 text-xs font-medium text-muted hover:bg-sunken hover:text-ink">
            <RotateCcw className="size-4" />Tozalash
          </button>
          {template.source && (
            <a href={template.source} target="_blank" rel="noreferrer" className="flex items-center gap-1.5 rounded-full px-3 py-2 text-xs font-medium text-muted hover:bg-sunken hover:text-ink">
              <ExternalLink className="size-4" />Manba
            </a>
          )}
        </div>
      </div>
    </div>
  );

  const titleBlock = (
    <div>
      <nav className="flex flex-wrap items-center gap-1.5 text-xs text-muted">
        <button type="button" onClick={() => (history.length > 1 ? history.back() : navigate('/catalog'))} className="flex min-h-6 items-center gap-1 hover:text-ink"><ArrowLeft className="size-3.5" />Orqaga</button>
        <span>·</span>{special ? <Link to="/special" className="inline-flex min-h-6 items-center hover:text-ink">Maxsus bo‘lim</Link> : <Link to="/catalog" className="inline-flex min-h-6 items-center hover:text-ink">Katalog</Link>}
        {section && <><span>/</span><Link to={`/catalog?node=${section.id}`} className="inline-flex min-h-6 items-center hover:text-ink">{section.title}</Link></>}
      </nav>
      <h1 className="display mt-3 text-[28px] font-semibold leading-[1.15] sm:text-[34px]">{template.title}</h1>
      {template.original_title !== template.title && <p className="mt-2 font-serif text-[15px] text-faint" title={template.original_title}>{template.original_title}</p>}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {template.kind === 'standard' && <Badge className="font-mono">№ {template.id}</Badge>}
        {template.kind === 'special' && <Badge tone="ok"><KeyRound className="size-3" />Maxsus · bepul</Badge>}
        {template.kind === 'custom' && <Badge tone="media">Admin shabloni</Badge>}
        <Badge tone="deep">{template.fields.length} maydon</Badge>
        {template.roles.map((r) => <Badge key={r.id} tone="neutral">{r.title}</Badge>)}
        {draft.restored && <Badge tone="brand">Qoralama tiklandi · {relativeDay(new Date(draft.saved_at).toISOString())}</Badge>}
      </div>
    </div>
  );

  return (
    <Container className="py-6 lg:py-8">
      {desktop ? (
        <div className="grid grid-cols-[minmax(0,1.25fr)_minmax(400px,1fr)] gap-8">
          <div className="sticky top-[calc(var(--header-h)+16px)] h-[calc(100dvh-var(--header-h)-32px)]">{previewPane}</div>
          <div className="min-w-0 space-y-5">
            {titleBlock}
            {buyBox}
            {issuerCard}
            {quickFill}
            {formPane}
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {titleBlock}
          {buyBox}
          <div className="flex justify-center">
            <Segmented value={view} onChange={setView} options={[{ value: 'form', label: 'Maydonlar' }, { value: 'preview', label: 'Ko‘rinish' }]} />
          </div>
          {view === 'form' ? <>{issuerCard}{quickFill}{formPane}</> : <div className="h-[75dvh]">{previewPane}</div>}
        </div>
      )}

      <Modal open={!!result} onClose={() => setResult(null)} size="sm"
        title={<span className="flex items-center gap-2"><CheckCircle2 className="size-5 text-ok" />Hujjat tayyor</span>}
        footer={<>
          <Button onClick={() => { setResult(null); navigate('/archive'); }}>Hujjatlarim</Button>
          <Button variant="primary" icon={Download} onClick={() => result && download(result.seq)}>Qayta yuklab olish</Button>
        </>}>
        {result && (
          <div className="space-y-3 text-sm">
            <p className="text-muted">Word fayl yuklab olinmoqda. Hujjat arxivga saqlandi va istalgan vaqtda qayta yuklab olinadi.</p>
            {result.telegram && <p className="flex items-center gap-2 rounded-xl bg-[#1a7cab]/10 px-3 py-2 text-xs text-[#1b7fb0]"><Send className="size-3.5" />Nusxasi Telegram chatingizga ham yuborilmoqda.</p>}
            <div className="rounded-xl bg-sunken p-3">
              <div className="font-mono text-xs text-brand">{result.document_id}</div>
              <div className="mt-0.5 break-all text-xs text-muted">{result.filename}</div>
              <a className="mt-2 inline-block text-xs font-medium text-brand hover:underline" href={archiveApi.downloadUrl(result.seq)}>To‘g‘ridan-to‘g‘ri havola</a>
            </div>
            <button type="button" className="text-xs font-medium text-muted underline-offset-2 hover:text-ink hover:underline"
              onClick={() => { draft.reset(); setResult(null); setTouched(new Set()); setSubmitted(false); }}>
              Formani tozalab, yangisini boshlash
            </button>
          </div>
        )}
      </Modal>
      <TopupModal open={topup} onClose={() => setTopup(false)} />
    </Container>
  );
}

function StudioSkeleton() {
  return (
    <div className="mx-auto max-w-[1400px] space-y-4 px-4 py-8 sm:px-6">
      <Skeleton className="h-24 w-full rounded-2xl" />
      <div className="grid gap-4 lg:grid-cols-[440px_1fr]">
        <Skeleton className="h-[60vh] rounded-2xl" />
        <Skeleton className="hidden h-[60vh] rounded-2xl lg:block" />
      </div>
    </div>
  );
}
