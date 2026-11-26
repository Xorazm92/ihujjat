import {
  Archive, BarChart3, Building2, Calculator, Clapperboard, FileStack, Flame, LayoutDashboard, ListChecks, type LucideIcon,
  KeyRound, ShieldCheck, Sparkles, UserRound, Wallet,
} from 'lucide-react';

export interface NavItem { to: string; label: string; icon: LucideIcon; match?: string[]; keywords?: string; requires?: 'login' | 'admin' }
export interface NavGroup { id: 'docs' | 'media'; title: string; items: NavItem[] }

export const NAVIGATION: NavGroup[] = [
  {
    id: 'docs',
    title: 'iHujjat',
    items: [
      { to: '/', label: 'Bosh sahifa', icon: LayoutDashboard, keywords: 'dashboard asosiy' },
      { to: '/catalog', label: 'Hujjatlar katalogi', icon: FileStack, match: ['/catalog', '/studio'], keywords: 'shablon shartnoma ariza' },
      { to: '/companies', label: 'Firmalarim', icon: Building2, keywords: 'rekvizit korxona' },
      { to: '/archive', label: 'Hujjatlarim', icon: Archive, keywords: 'arxiv tarix word docx' },
      { to: '/wallet', label: 'Hisobim', icon: Wallet, keywords: 'ucoin balans to‘lov' },
      { to: '/profile', label: 'Profil va maxfiylik', icon: UserRound, keywords: 'ism telefon rozilik mydata o‘chirish', requires: 'login' },
      { to: '/special', label: 'Maxsus bo‘lim', icon: KeyRound, keywords: 'buxgalteriya xizmat shartnoma bepul hamkor', requires: 'login' },
      { to: '/admin', label: 'Boshqaruv', icon: ShieldCheck, keywords: 'admin owner panel shablon xabar statistika', requires: 'admin' },
    ],
  },
  {
    id: 'media',
    title: 'FinCo media',
    items: [
      { to: '/media/course', label: 'Master video kurs', icon: Clapperboard, keywords: 'ssenariy dars teleprompter' },
      { to: '/media/production', label: 'Ishlab chiqarish', icon: ListChecks, keywords: 'reja status suratga olish' },
      { to: '/media/tax', label: 'Soliq simulyatori', icon: Calculator, keywords: 'qqs aylanma 1 milliard' },
      { to: '/media/creator', label: 'Sarlavha va xuk', icon: Sparkles, keywords: 'ctr hook generator' },
      { to: '/media/formats', label: 'Virusli formatlar', icon: Flame, keywords: 'shorts reels' },
      { to: '/media/competitors', label: 'Raqobatchilar', icon: BarChart3, keywords: 'tahlil kanal youtube' },
    ],
  },
];

/** Bo‘lim foydalanuvchiga ko‘rinadimi (kirish / admin huquqi). */
export const canSee = (item: NavItem, s: { loggedIn: boolean; admin: boolean }) =>
  !item.requires || (item.requires === 'login' ? s.loggedIn : s.admin);

export const isActive = (item: NavItem, path: string) =>
  item.to === '/' ? path === '/' : (item.match ?? [item.to]).some((m) => path === m || path.startsWith(m + '/'));
