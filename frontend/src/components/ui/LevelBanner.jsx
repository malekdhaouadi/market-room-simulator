import { useState } from 'react'
import { Info, X } from 'lucide-react'

const NIVEAU_RANK = { DEBUTANT: 0, INTERMEDIAIRE: 1, EXPERT: 2 }

export default function LevelBanner({ minNiveau, userNiveau }) {
  const [dismissed, setDismissed] = useState(false)

  if (dismissed) return null
  if ((NIVEAU_RANK[userNiveau] ?? 0) >= (NIVEAU_RANK[minNiveau] ?? 0)) return null

  const label = minNiveau === 'INTERMEDIAIRE' ? 'Intermédiaire' : 'Expert'

  return (
    <div
      role="status"
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        padding: '8px 12px',
        marginBottom: 12,
        borderRadius: 'var(--radius-ctl)',
        background: 'var(--info-soft)',
        border: '1px solid var(--cerulean)',
        fontSize: 13,
        color: 'var(--java)',
      }}
    >
      <Info size={16} aria-hidden="true" />
      <span style={{ flex: 1 }}>
        Cette page est recommandée au niveau {label}.
      </span>
      <button
        type="button"
        aria-label="Fermer"
        onClick={() => setDismissed(true)}
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: 4,
          border: 'none',
          background: 'transparent',
          cursor: 'pointer',
          color: 'var(--text-dim)',
          borderRadius: 'var(--radius-ctl)',
        }}
      >
        <X size={14} />
      </button>
    </div>
  )
}
