import { useEffect, useRef, useState } from 'react'
import {
  Activity,
  BrainCircuit,
  BriefcaseBusiness,
  ChartCandlestick,
  ChevronDown,
  ClipboardList,
  GraduationCap,
  House,
  Menu,
  ShieldAlert,
  Trophy,
  Umbrella,
  X,
} from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import useAuth from '../../context/useAuth'
import useMarketData from '../../context/useMarketData'
import ErrorBoundary from '../ErrorBoundary'
import MarketPulse from '../market/MarketPulse'
import MarketClock from './MarketClock'
import TopbarChips from './TopbarChips'
import UserMenu from './UserMenu'
import './layout.css'
import './topnav.css'

// Navigation de l'utilisateur : une barre en haut avec trois menus déroulants
const NAV_GROUPS = [
  {
    label: 'Investir',
    links: [
      { to: '/markets', label: 'Marchés', Icon: ChartCandlestick, hint: 'Cours et graphiques des actifs' },
      { to: '/orders', label: 'Trading', Icon: ClipboardList, hint: 'Historique et suivi des ordres' },
      { to: '/portfolio', label: 'Portefeuille', Icon: BriefcaseBusiness, hint: 'Positions, stop-loss, performance' },
    ],
  },
  {
    label: 'Analyser',
    links: [
      { to: '/risk', label: 'Analyse du risque', Icon: ShieldAlert, hint: 'VaR, Sharpe, drawdown, contributions' },
      { to: '/ai', label: 'Prédictions IA', Icon: BrainCircuit, hint: 'Direction du lendemain expliquée' },
      { to: '/stress', label: 'Stress tests bancaires', Icon: Activity, hint: 'Scénarios EBA sur banques réelles' },
      { to: '/assurance', label: 'Assurance', Icon: Umbrella, hint: 'Tarification auto, habitation, vie' },
    ],
  },
  {
    label: 'Apprendre',
    links: [
      { to: '/learn', label: 'Formation', Icon: GraduationCap, hint: 'Leçons, quiz et capital à débloquer' },
      { to: '/classement', label: 'Classement', Icon: Trophy, hint: 'Classement des apprenants par XP' },
    ],
  },
]

const routeTitles = {
  '/': { section: 'Accueil', title: 'Vue d’ensemble' },
  '/markets': { section: 'Investir', title: 'Marchés' },
  '/orders': { section: 'Investir', title: 'Trading' },
  '/portfolio': { section: 'Investir', title: 'Portefeuille' },
  '/risk': { section: 'Analyser', title: 'Analyse du risque' },
  '/ai': { section: 'Analyser', title: 'Prédictions IA' },
  '/stress': { section: 'Analyser', title: 'Stress tests bancaires' },
  '/assurance': { section: 'Analyser', title: 'Assurance' },
  '/learn': { section: 'Apprendre', title: 'Formation' },
  '/classement': { section: 'Apprendre', title: 'Classement' },
}

function getRouteTitle(pathname) {
  if (routeTitles[pathname]) return routeTitles[pathname]
  const assetPath = /^\/markets\/([^/]+)$/.exec(pathname)
  if (assetPath) {
    let symbole = assetPath[1]
    try { symbole = decodeURIComponent(symbole) } catch { symbole = assetPath[1] }
    return { section: 'Investir', title: `Actif · ${symbole}` }
  }
  return { section: 'Kairo', title: 'Kairo' }
}

function isGroupActive(group, pathname) {
  return group.links.some(({ to }) => pathname === to || pathname.startsWith(`${to}/`))
}

function NavGroup({ group, pathname, open, onToggle, onClose }) {
  const ref = useRef(null)
  const active = isGroupActive(group, pathname)

  useEffect(() => {
    if (!open) return undefined
    function onPointer(event) {
      if (ref.current && !ref.current.contains(event.target)) onClose()
    }
    function onKey(event) {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open, onClose])

  const panelId = `topnav-panel-${group.label}`
  return (
    <div className={`topnav-group${open ? ' is-open' : ''}`} ref={ref}>
      <button
        type="button"
        className={`topnav-trigger${active ? ' active' : ''}`}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={onToggle}
      >
        {group.label}
        <ChevronDown size={15} aria-hidden="true" className="topnav-chevron" />
      </button>
      <div className="topnav-panel" id={panelId} hidden={!open}>
        {group.links.map(({ to, label, Icon, hint }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `topnav-item${isActive ? ' active' : ''}`}
            onClick={onClose}
          >
            <Icon size={18} aria-hidden="true" />
            <span className="topnav-item-text">
              <strong>{label}</strong>
              <small>{hint}</small>
            </span>
          </NavLink>
        ))}
      </div>
    </div>
  )
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const { lastUpdate } = useMarketData()
  const { pathname } = useLocation()
  const route = getRouteTitle(pathname)
  const isDashboard = pathname === '/'
  const [openGroup, setOpenGroup] = useState(null)
  const [mobileOpen, setMobileOpen] = useState(false)

  // Referme les menus à chaque changement de page
  useEffect(() => {
    setOpenGroup(null)
    setMobileOpen(false)
  }, [pathname])

  return (
    <div className="app-shell app-shell-top">
      <header className="topnav">
        <NavLink className="topnav-brand" to="/" aria-label="Kairo, accueil">
          <img src="/logo.jpg" alt="" />
          <span>KAIRO.</span>
        </NavLink>

        <button
          type="button"
          className="topnav-burger"
          aria-label={mobileOpen ? 'Fermer le menu' : 'Ouvrir le menu'}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((v) => !v)}
        >
          {mobileOpen ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
        </button>

        <nav className={`topnav-menu${mobileOpen ? ' is-mobile-open' : ''}`} aria-label="Navigation principale">
          <NavLink to="/" end className={({ isActive }) => `topnav-trigger${isActive ? ' active' : ''}`}>
            <House size={15} aria-hidden="true" />
            Accueil
          </NavLink>
          {NAV_GROUPS.map((group) => (
            <NavGroup
              key={group.label}
              group={group}
              pathname={pathname}
              open={openGroup === group.label}
              onToggle={() => setOpenGroup((g) => (g === group.label ? null : group.label))}
              onClose={() => setOpenGroup(null)}
            />
          ))}
        </nav>

        <div className="topbar-actions">
          <MarketClock />
          <span className="last-updated">
            Mise à jour <span className="num">{lastUpdate || '—'}</span>
          </span>
          <TopbarChips />
          <UserMenu user={user} logout={logout} />
        </div>
      </header>

      {!isDashboard && <MarketPulse compact />}

      <div className="topnav-page-head">
        <div className="breadcrumb">
          <span>{route.section}</span>
          {route.section !== route.title && (
            <>
              <span aria-hidden="true">/</span>
              <span>{route.title}</span>
            </>
          )}
        </div>
        <div className="page-title" aria-hidden="true">{route.title}</div>
      </div>

      <main className="page-content topnav-content">
        {isDashboard && <MarketPulse />}
        <h1 className="visually-hidden">{route.title}</h1>
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
      <footer className="workspace-footer">
        Plateforme pédagogique : aucune transaction réelle.
      </footer>
    </div>
  )
}
