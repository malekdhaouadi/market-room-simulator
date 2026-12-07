/**
 * ParcoursTabs – world selector.
 * Lower parcours than the user's niveau show "Révision (facultatif)".
 * Higher ones show a lock and a friendly tooltip.
 */
import { Lock } from 'lucide-react'

const PARCOURS_LIST = [
  { key: 'DEBUTANT',      label: 'Monde 1', subtitle: 'Les fondations',  minNiveau: 0 },
  { key: 'INTERMEDIAIRE', label: 'Monde 2', subtitle: "L'analyste",      minNiveau: 1 },
  { key: 'EXPERT',        label: 'Monde 3', subtitle: 'Le stratège',     minNiveau: 2 },
]
const NIVEAU_RANK   = { DEBUTANT: 0, INTERMEDIAIRE: 1, EXPERT: 2 }
const NIVEAU_REQUIS = { INTERMEDIAIRE: 'Intermédiaire', EXPERT: 'Expert' }

function ProgressRing({ pct, active }) {
  const r    = 11
  const c    = 2 * Math.PI * r
  const dash = c - (pct / 100) * c
  const color = active ? 'var(--cream)' : 'var(--sceptre)'
  const track = active
    ? 'color-mix(in srgb, var(--cream) 25%, transparent)'
    : 'var(--surface-alt)'
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
      <circle cx="14" cy="14" r={r} fill="none" stroke={track} strokeWidth="3" />
      <circle
        cx="14" cy="14" r={r}
        fill="none"
        stroke={color}
        strokeWidth="3"
        strokeDasharray={c}
        strokeDashoffset={dash}
        strokeLinecap="round"
        transform="rotate(-90 14 14)"
        style={{ transition: 'stroke-dashoffset 600ms var(--ease-out)' }}
      />
    </svg>
  )
}

export default function ParcoursTabs({ parcours, onChange, progress }) {
  const userNiveau  = progress?.niveau ?? 'DEBUTANT'
  const isAdmin     = progress?.role === 'ADMINISTRATEUR'
  const progressPct = progress?.progression_parcours_pct ?? {}
  const userRank    = NIVEAU_RANK[userNiveau] ?? 0

  return (
    <div className="parcours-tabs" role="tablist" aria-label="Mondes">
      {PARCOURS_LIST.map(({ key, label, subtitle, minNiveau }) => {
        const locked     = !isAdmin && userRank < minNiveau
        const isRevision = !locked && userRank > minNiveau
        const active     = parcours === key
        const pct        = progressPct[key] ?? 0
        const tooltip    = locked ? `Niveau requis : ${NIVEAU_REQUIS[key]}` : undefined

        const displayLabel = isRevision
          ? `${label} — Révision (facultatif)`
          : label

        const ariaLabel = [
          displayLabel,
          subtitle,
          locked ? '(verrouillé)' : '',
          `${Math.round(pct)} %`,
        ].filter(Boolean).join(' · ')

        return (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={active}
            aria-label={ariaLabel}
            className={`parcours-tab${active ? ' is-active' : ''}`}
            disabled={locked}
            title={tooltip}
            onClick={() => !locked && onChange(key)}
          >
            <div className="ring-wrap" aria-hidden="true">
              <ProgressRing pct={pct} active={active} />
            </div>
            {locked ? <Lock size={14} aria-hidden="true" /> : null}
            <span style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 0 }}>
              <span>{label}</span>
              <span style={{ fontSize: 10, opacity: .7, lineHeight: 1.2 }}>{subtitle}</span>
            </span>
            <span style={{ fontSize: 10, opacity: .65 }}>{Math.round(pct)}&thinsp;%</span>
          </button>
        )
      })}
    </div>
  )
}
