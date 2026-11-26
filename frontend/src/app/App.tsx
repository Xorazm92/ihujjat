import { FileQuestion } from 'lucide-react';
import { Component, lazy, type ReactNode, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';

// Buyruqlar oynasi (Ctrl+K) faqat birinchi ochilganda yuklanadi — dastlabki JS kichikroq.
const CommandPalette = lazy(() => import('@/widgets/command-palette').then((m) => ({ default: m.CommandPalette })));
import { matchPath, navigate, useLocation } from '@/shared/lib/router';
import { applySeo, PRIVATE_ROBOTS, SITE } from '@/shared/lib/seo';
import { useHotkey, useStoredState } from '@/shared/lib/utils';
import { OverlayProvider } from '@/shared/ui/overlay';
import { Button, EmptyState, Spinner } from '@/shared/ui/primitives';
import { motion } from '@/shared/ui/motion';
import { AppShell, Container } from '@/widgets/app-shell';
import { LoginHost } from '@/features/auth';
import { LegalHost } from '@/features/legal';
import { ROUTES } from './routes';

class ErrorBoundary extends Component<{ children: ReactNode; resetKey: string }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidUpdate(prev: { resetKey: string }) {
    if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null });
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <EmptyState icon={FileQuestion} title="Sahifada xatolik yuz berdi" text={this.state.error.message}
        action={<Button variant="primary" onClick={() => location.reload()}>Qayta yuklash</Button>} />
    );
  }
}

function useTheme() {
  const [stored, setStored] = useStoredState<'light' | 'dark' | null>('ih.theme', null);
  const system = typeof matchMedia !== 'undefined' && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  const theme = stored ?? system;
  useEffect(() => { document.documentElement.classList.toggle('dark', theme === 'dark'); }, [theme]);
  return { theme, toggle: () => setStored(theme === 'dark' ? 'light' : 'dark') } as const;
}

export function App() {
  const { path } = useLocation();
  const { theme, toggle } = useTheme();
  const [palette, setPalette] = useState(false);
  const [paletteLoaded, setPaletteLoaded] = useState(false);
  useEffect(() => { if (palette) setPaletteLoaded(true); }, [palette]);
  const closePalette = useCallback(() => setPalette(false), []);

  useHotkey('mod+k', (e) => { e.preventDefault(); setPalette((p) => !p); });
  useHotkey('/', (e) => {
    const t = e.target as HTMLElement;
    if (!['INPUT', 'TEXTAREA', 'SELECT'].includes(t.tagName) && !t.isContentEditable) { e.preventDefault(); setPalette(true); }
  });
  useEffect(() => {
    const open = () => setPalette(true);
    window.addEventListener('ih:palette', open);
    return () => window.removeEventListener('ih:palette', open);
  }, []);

  const match = useMemo(() => {
    for (const r of ROUTES) {
      const params = matchPath(r.path, path);
      if (params) return { route: r, params };
    }
    return null;
  }, [path]);

  // Ommaviy sahifalar metadata'ni o‘zi qo‘yadi; shaxsiy va topilmagan sahifalar — noindex.
  useEffect(() => {
    if (match?.route.indexable) return;
    applySeo({ title: `${match?.route.title ?? 'Sahifa topilmadi'} — ${SITE}`, robots: PRIVATE_ROBOTS, canonical: null });
  }, [match]);
  // Birinchi ochilishda animatsiya yo‘q (LCP kechikmasin); faqat sahifalararo o‘tishda.
  const firstRender = useRef(true);
  useEffect(() => { firstRender.current = false; }, []);

  return (
    <OverlayProvider>
      <AppShell theme={theme} onToggleTheme={toggle} onOpenPalette={() => setPalette(true)}>
        <ErrorBoundary resetKey={path}>
          <Suspense fallback={<div className="grid min-h-[40vh] place-items-center"><Spinner /></div>}>
            <motion.div key={match?.route.path ?? path} initial={firstRender.current ? false : { opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}>
              {match?.route.bleed ? match.route.render(match.params) : (
                <Container className="py-8 lg:py-12">
                  {match ? match.route.render(match.params) : (
                    <EmptyState level="h1" icon={FileQuestion} title="Sahifa topilmadi" text="Havola eskirgan yoki noto‘g‘ri yozilgan."
                      action={<Button variant="primary" onClick={() => navigate('/')}>Bosh sahifaga</Button>} />
                  )}
                </Container>
              )}
            </motion.div>
          </Suspense>
        </ErrorBoundary>
      </AppShell>
      {paletteLoaded && <Suspense fallback={null}><CommandPalette open={palette} onClose={closePalette} onToggleTheme={toggle} /></Suspense>}
      <LoginHost />
      <LegalHost />
    </OverlayProvider>
  );
}
