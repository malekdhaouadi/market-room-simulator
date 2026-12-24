import { Database, LayoutDashboard, ScrollText, Users } from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import useAuth from '../../context/useAuth'
import ErrorBoundary from '../ErrorBoundary'
import UserMenu from './UserMenu'
import './layout.css'

// Espace administrateur : menu latéral dédié, sans trading ni formation
const ADMIN_LINKS = [
  { to: '/admin', label: 'Tableau de bord', Icon: LayoutDashboard, end: true },
  { to: '/admin/utilisateurs', label: 'Utilisateurs', Icon: Users },
  { to: '/admin/journal', label: 'Journal d’audit', Icon: ScrollText },
  { to: '/admin/donnees', label: 'Données', Icon: Database },
]

const TITLES = {
  '/admin': 'Tableau de bord',
  '/admin/utilisateurs': 'Utilisateurs',
  '/admin/journal': 'Journal d’audit',
  '/admin/donnees': 'Données de la plateforme',
}

export default function AdminLayout() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const title = TITLES[pathname] ?? 'Administration'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink className="brand" to="/admin" aria-label="Kairo, administration">
          <img src="/logo.jpg" alt="Kairo" />
          <span>KAIRO.</span>
        </NavLink>
        <nav className="main-nav" aria-label="Navigation administrateur">
          <span className="nav-section-title">ADMINISTRATION</span>
          {ADMIN_LINKS.map(({ to, label, Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              title={label}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={18} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="sidebar-caption">ESPACE ADMINISTRATEUR</span>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <div className="page-heading">
            <div className="breadcrumb">
              <span>Administration</span>
              <span aria-hidden="true">/</span>
              <span>{title}</span>
            </div>
            <div className="page-title" aria-hidden="true">{title}</div>
          </div>
          <div className="topbar-actions">
            <UserMenu user={user} logout={logout} />
          </div>
        </header>
        <main className="page-content">
          <h1 className="visually-hidden">{title}</h1>
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </main>
        <footer className="workspace-footer">
          Espace administrateur Kairo — plateforme pédagogique.
        </footer>
      </div>
    </div>
  )
}
