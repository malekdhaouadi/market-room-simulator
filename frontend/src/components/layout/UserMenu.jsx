import { LogOut } from 'lucide-react'
import manifest from '../../animations/sprites.manifest.json'
import './account-menu.css'

function initials(name = '') {
  return name.trim().split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]).join('').toLocaleUpperCase('fr-FR') || '?'
}

function AvatarDisplay({ user }) {
  const avatarKey = user?.id ? localStorage.getItem(`kairo_avatar_${user.id}`) : null
  const entry = avatarKey ? manifest[avatarKey] : null
  if (entry && entry.type === 'static') {
    return (
      <img
        className="account-avatar account-avatar-sprite"
        src={entry.src}
        alt=""
        aria-hidden="true"
        style={{ width: 32, height: 32, objectFit: 'contain', borderRadius: '50%' }}
      />
    )
  }
  return <span className="account-avatar" aria-hidden="true">{initials(user?.nom)}</span>
}

export default function UserMenu({ user, logout }) {
  const role = user?.role === 'ADMINISTRATEUR' ? 'Administrateur' : 'Utilisateur'
  return (
    <details className="account-menu">
      <summary className="account-trigger" aria-label="Ouvrir le menu du compte">
        <AvatarDisplay user={user} />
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

