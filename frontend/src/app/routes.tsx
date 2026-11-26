/** Marshrutlar jadvali. Bosh sahifadan boshqa barcha sahifalar alohida bo‘lakda (lazy) yuklanadi. */
import { lazy, type ReactNode } from 'react';
import { DashboardPage } from '@/pages/dashboard/DashboardPage';

/** Sahifani alohida bo‘lakda yuklash (birinchi ochilishda bosh sahifa tezroq). */
const media = <K extends string, P extends object = object>(name: K, load: () => Promise<Record<K, (props: P) => ReactNode>>) =>
  lazy(() => load().then((m) => ({ default: m[name] })));

const CoursePage = media('CoursePage', () => import('@/pages/media/CoursePage'));
const ProductionPage = media('ProductionPage', () => import('@/pages/media/ProductionPage'));
const TaxPage = media('TaxPage', () => import('@/pages/media/TaxPage'));
const CreatorPage = media('CreatorPage', () => import('@/pages/media/CreatorPage'));
const FormatsPage = media('FormatsPage', () => import('@/pages/media/FormatsPage'));
const CompetitorsPage = media('CompetitorsPage', () => import('@/pages/media/CompetitorsPage'));
const ArchivePage = media('ArchivePage', () => import('@/pages/archive/ArchivePage'));
const CatalogPage = media('CatalogPage', () => import('@/pages/catalog/CatalogPage'));
const CompaniesPage = media('CompaniesPage', () => import('@/pages/companies/CompaniesPage'));
const StudioPage = media('StudioPage', () => import('@/pages/studio/StudioPage'));
const WalletPage = media('WalletPage', () => import('@/pages/wallet/WalletPage'));
const ProfilePage = media('ProfilePage', () => import('@/pages/profile/ProfilePage'));
const SpecialPage = media('SpecialPage', () => import('@/pages/special/SpecialPage'));
const AdminPage = media('AdminPage', () => import('@/pages/admin/AdminPage'));

/** bleed: sahifa o‘zi to‘liq kenglikda (bannerlar bilan) chiziladi; aks holda standart konteynerga o‘raladi. */
/** indexable: sahifa o‘z SEO metadata'sini (useSeo) o‘rnatadi va qidiruvga ochiq; qolganlari — noindex. */
export interface Route { path: string; title: string; bleed?: boolean; indexable?: boolean; render: (params: Record<string, string>) => ReactNode }

export const ROUTES: Route[] = [
  { path: '/', title: 'Bosh sahifa', bleed: true, indexable: true, render: () => <DashboardPage /> },
  { path: '/catalog', title: 'Katalog', bleed: true, indexable: true, render: () => <CatalogPage /> },
  { path: '/studio/:id', title: 'Hujjat studiyasi', bleed: true, indexable: true, render: (p) => <StudioPage key={p.id} id={p.id} /> },
  { path: '/companies', title: 'Firmalarim', render: () => <CompaniesPage /> },
  { path: '/archive', title: 'Hujjatlarim', render: () => <ArchivePage /> },
  { path: '/wallet', title: 'Hisobim', render: () => <WalletPage /> },
  { path: '/profile', title: 'Profil va maxfiylik', render: () => <ProfilePage /> },
  { path: '/special', title: 'Maxsus bo‘lim', render: () => <SpecialPage /> },
  { path: '/admin', title: 'Boshqaruv', render: () => <AdminPage /> },
  { path: '/media/course', title: 'Master video kurs', render: () => <CoursePage /> },
  { path: '/media/production', title: 'Ishlab chiqarish', render: () => <ProductionPage /> },
  { path: '/media/tax', title: 'Soliq simulyatori', render: () => <TaxPage /> },
  { path: '/media/creator', title: 'Sarlavha va xuk', render: () => <CreatorPage /> },
  { path: '/media/formats', title: 'Virusli formatlar', render: () => <FormatsPage /> },
  { path: '/media/competitors', title: 'Raqobatchilar', render: () => <CompetitorsPage /> },
];
