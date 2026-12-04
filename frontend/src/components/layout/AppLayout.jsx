import {
  Activity,
  BrainCircuit,
  BriefcaseBusiness,
  ChartCandlestick,
  ClipboardList,
  LogOut,
  ShieldAlert,
  Users,
} from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import useAuth from '../../context/useAuth'
import useMarketData from '../../context/useMarketData'
import ErrorBoundary from '../ErrorBoundary'
import MarketPulse from '../market/MarketPulse'
import MarketClock from './MarketClock'
import './layout.css'
import './account-menu.css'

const workspaceLinks = [
  { to: '/', label: 'Vue d’ensemble', Icon: BriefcaseBusiness, end: true },
  { to: '/markets', label: 'Marchés', Icon: ChartCandlestick },
  { to: '/orders', label: 'Trading', Icon: ClipboardList },
  { to: '/portfolio', label: 'Portefeuille', Icon: BriefcaseBusiness },
  { to: '/risk', label: 'Analyse du risque', Icon: ShieldAlert },
  { to: '/ai', label: 'Prédictions IA', Icon: BrainCircuit },
  { to: '/stress', label: 'Stress tests bancaires', Icon: Activity },
  { to: '/assurance', label: 'Assurance', Icon: ShieldAlert },
]

const routeTitles = {
  '/': { section: 'Vue d’ensemble', title: 'Vue d’ensemble' },
  '/markets': { section: 'Marchés', title: 'Marchés' },
  '/orders': { section: 'Trading', title: 'Trading' },
  '/portfolio': { section: 'Portefeuille', title: 'Portefeuille' },
  '/risk': { section: 'Gestion des risques', title: 'Analyse du risque' },
  '/ai': { section: 'Intelligence de marché', title: 'Prédictions IA' },
  '/stress': { section: 'Gestion des risques', title: 'Stress tests bancaires' },
  '/assurance': { section: 'Assurance', title: 'Assurance' },
  '/admin': { section: 'Gestion', title: 'Administration' },
}

function getRouteTitle(pathname) {
  if (routeTitles[pathname]) return routeTitles[pathname]
  const assetPath = /^\/markets\/([^/]+)$/.exec(pathname)
  if (assetPath) {
    let symbole = assetPath[1]
    try {
      symbole = decodeURIComponent(symbole)
    } catch {
      symbole = assetPath[1]
    }
    return { section: 'Marchés', title: `Actif · ${symbole}` }
  }
  return { section: 'Espace de travail', title: 'Kairo' }
}

function initials(name = '') {
  return name.trim().split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toLocaleUpperCase('fr-FR') || '?'
}

function UserMenu({ user, logout }) {
  const role = user?.role === 'ADMINISTRATEUR' ? 'Administrateur' : 'Utilisateur'
  return (
    <details className="account-menu">
      <summary className="account-trigger" aria-label="Ouvrir le menu du compte">
        <span className="account-avatar" aria-hidden="true">{initials(user?.nom)}</span>
        <span className="account-trigger-name">{user?.nom}</span>
      </summary>
      <div className="account-popover">
        <strong>{user?.nom}</strong>
        <span>{user?.email}</span>
        <span>{role}{user?.niveau ? ` · Niveau ${user.niveau}` : ''}</span>
        <button type="button" className="account-logout" onClick={logout}>
          <LogOut size={18} aria-hidden="true" />
          Déconnexion
        </button>
      </div>
    </details>
  )
}

function NavigationLink({ link }) {
  const { to, label, Icon, end } = link
  return (
    <NavLink
      className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
      end={end}
      to={to}
      title={label}
    >
      <Icon size={18} aria-hidden="true" />
      <span>{label}</span>
    </NavLink>
  )
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const { lastUpdate } = useMarketData()
  const { pathname } = useLocation()
  const route = getRouteTitle(pathname)
  const isAdmin = user?.role === 'ADMINISTRATEUR'
  const isDashboard = pathname === '/'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink className="brand" to="/" aria-label="Kairo, accueil">
          <img src="/logo.jpg" alt="Kairo" />
          <span>KAIRO.</span>
        </NavLink>
        <nav className="main-nav" aria-label="Navigation principale">
          <span className="nav-section-title">ESPACE DE TRAVAIL</span>
          {workspaceLinks.map((link) => <NavigationLink key={link.to} link={link} />)}
          {isAdmin && (
            <>
              <span className="nav-section-title nav-section-management">GESTION</span>
              <NavigationLink link={{ to: '/admin', label: 'Administration', Icon: Users }} />
            </>
          )}
        </nav>
        <div className="sidebar-footer">
          <span className="sidebar-caption">ENVIRONNEMENT DE SIMULATION</span>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <div className="page-heading">
            <div className="breadcrumb">
              <span>Espace de travail</span>
              <span aria-hidden="true">/</span>
              <span>{route.section}</span>
            </div>
            <div className="page-title" aria-hidden="true">{route.title}</div>
          </div>
          <div className="topbar-actions">
            <MarketClock />
            <span className="last-updated">
              Dernière mise à jour <span className="num">{lastUpdate || '—'}</span>
            </span>
            <UserMenu user={user} logout={logout} />
          </div>
        </header>
        {!isDashboard && <MarketPulse compact />}
        <main className="page-content">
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
    </div>
  )
}
