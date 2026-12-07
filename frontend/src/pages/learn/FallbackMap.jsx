/**
 * FallbackMap – clean vertical dotted-connector map when no image is available.
 * Rendered for EXPERT until map-expert.jpg is processed.
 */
import { useNavigate } from 'react-router-dom'
import { Check, Crown, Lock } from 'lucide-react'
import useReducedMotion from '../../animations/useReducedMotion'

function FallbackNode({ lecon, isBoss }) {
  const navigate  = useNavigate()
  const isDone    = lecon.statut === 'TERMINE'
  const isActive  = lecon.statut === 'DEBLOQUE'
  const isLocked  = lecon.statut === 'VERROUILLE'
  const reduced   = useReducedMotion()

  const cls = [
    'gm-fallback-node',
    isBoss   ? 'is-boss'   : '',
    isDone   ? 'is-done'   : '',
    isActive ? 'is-active' : '',
    isLocked ? 'is-locked' : '',
  ].filter(Boolean).join(' ')

  const ariaLabel = `Niveau ${lecon.ordre} · ${lecon.titre}${isLocked ? ' (verrouillé)' : isDone ? ' (terminé)' : ''}`

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
      {isActive && (
        <div className="gm-bubble" style={{ position: 'static', transform: 'none', marginBottom: 4 }} aria-hidden="true">
          Jouer
        </div>
      )}
      <button
        type="button"
        className={cls}
        aria-label={ariaLabel}
        disabled={isLocked}
        tabIndex={isLocked ? -1 : 0}
        onClick={() => isActive && navigate(`/learn/lesson/${lecon.id}`)}
      >
        {isActive && !reduced && <span className="gm-pulse" aria-hidden="true" />}
        {isDone  && <Check  size={20} aria-hidden="true" color="var(--cream)" />}
        {isBoss  && !isDone && <Crown  size={18} aria-hidden="true" color={isLocked ? 'var(--text-dim)' : 'var(--sceptre)'} />}
        {isLocked && !isBoss && <Lock size={16} aria-hidden="true" />}
      </button>
      <span style={{ fontSize: 11, color: 'var(--text-dim)', textAlign: 'center', maxWidth: 72 }}>
        {lecon.titre}
      </span>
    </div>
  )
}

export default function FallbackMap({ lecons }) {
  const nodes = lecons?.lecons ?? []
  return (
    <div className="gm-fallback" aria-label="Carte des leçons">
      {nodes.map((lecon, i) => (
        <div key={lecon.id} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          {i > 0 && <div className="gm-fallback-connector" aria-hidden="true" />}
          <FallbackNode lecon={lecon} isBoss={lecon.ordre === nodes.length} />
        </div>
      ))}
    </div>
  )
}
