/**
 * MapNode – a single lesson pad on the illustrated game map.
 * Rendered at absolute % position supplied by GameMap.
 */
import { useNavigate } from 'react-router-dom'
import { Check, Crown, Lock } from 'lucide-react'

const NIVEAU_LABELS = {
  1: 'Niv. 1',
  2: 'Niv. 2',
  3: 'Niv. 3',
  4: 'Épreuve',
}

export default function MapNode({
  lecon,       // { id, ordre, titre, statut }
  position,    // { left: '%', top: '%' }
  seenDone,    // bool – already complete before this mount (star burst)
  isBoss,
  reduced,
}) {
  const navigate = useNavigate()
  const isDone   = lecon.statut === 'TERMINE'
  const isActive = lecon.statut === 'DEBLOQUE'
  const isLocked = lecon.statut === 'VERROUILLE'

  const padClass = [
    'gm-pad',
    isBoss  ? 'is-boss'   : '',
    isDone  ? 'is-done'   : '',
    isActive ? 'is-active' : '',
    isLocked ? 'is-locked' : '',
  ].filter(Boolean).join(' ')

  const ariaLabel = [
    `Niveau ${lecon.ordre}`,
    lecon.titre,
    isDone  ? '(terminé)'    : '',
    isLocked ? '(verrouillé)' : '',
  ].filter(Boolean).join(' · ')

  function handleClick() {
    if (isActive) navigate(`/learn/lesson/${lecon.id}`)
  }

  function handleKey(e) {
    if (isActive && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault()
      navigate(`/learn/lesson/${lecon.id}`)
    }
  }

  const content = (
    <div className="gm-node" style={{ left: position.left, top: position.top }}>
      {isActive && <div className="gm-bubble" aria-hidden="true">Jouer</div>}

      <button
        type="button"
        className={padClass}
        aria-label={ariaLabel}
        disabled={isLocked}
        tabIndex={isLocked ? -1 : 0}
        onClick={handleClick}
        onKeyDown={handleKey}
      >
        {isActive && !reduced && <span className="gm-pulse" aria-hidden="true" />}

        {isDone
          ? <Check size={isBoss ? 22 : 18} aria-hidden="true" color="var(--cerulean)" />
          : isBoss
            ? <Crown size={18} aria-hidden="true" color={isLocked ? 'var(--text-dim)' : 'var(--sceptre)'} />
            : isLocked
              ? <Lock size={15} aria-hidden="true" color="var(--cream)" />
              : null}

        {isDone && seenDone && (
          <span className="gm-star" aria-hidden="true">★</span>
        )}
      </button>

      <span className="gm-label">
        {NIVEAU_LABELS[lecon.ordre] ?? `Niv. ${lecon.ordre}`}
      </span>
    </div>
  )

  if (isLocked) {
    return (
      <div className="gm-tooltip-wrap" style={{ position: 'absolute', left: position.left, top: position.top }}>
        <div className="gm-node" style={{ position: 'relative', left: 'auto', top: 'auto' }}>
          <span className="gm-pad is-locked is-boss" role="img" aria-label={ariaLabel}>
            <Lock size={15} aria-hidden="true" color="var(--cream)" />
          </span>
          <span className="gm-label">
            {NIVEAU_LABELS[lecon.ordre] ?? `Niv. ${lecon.ordre}`}
          </span>
        </div>
        <span className="gm-tooltip-text" role="tooltip">Termine le niveau précédent</span>
      </div>
    )
  }

  return content
}
