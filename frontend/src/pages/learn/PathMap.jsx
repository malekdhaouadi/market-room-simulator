/**
 * PathMap – Duolingo-style zigzag lesson path with SVG connectors.
 * Nodes pop in with staggered animation; connectors draw via stroke-dashoffset.
 *
 * All positions are deterministic from constants (NODE_SIZE, H_GAP, V_GAP) —
 * no DOM measurement needed. No refs are read during render.
 */
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Check, Lock } from 'lucide-react'
import SpriteAnimation from '../../animations/SpriteAnimation'
import manifest from '../../animations/sprites.manifest.json'
import { spriteForLecon } from './lessonIconMap'
import useReducedMotion from '../../animations/useReducedMotion'

const BADGE_SPRITE = {
  badge_debutant:      'badge-debutant',
  badge_intermediaire: 'badge-intermediaire',
  badge_expert:        'badge-expert',
}

const COLS      = 3
const NODE_SIZE = 68
const H_GAP     = 90
const V_GAP     = 100

// ---------------------------------------------------------------------------
// Connector – animates stroke-dashoffset in an effect, never reads ref during render
// ---------------------------------------------------------------------------
function Connector({ x1, y1, x2, y2, done, reduced }) {
  const ref = useRef(null)
  // Length is computed from deterministic props — no DOM measurement.
  const len = Math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

  useEffect(() => {
    if (reduced || !ref.current) return
    // Set initial offset inside the effect (not during render).
    ref.current.style.strokeDashoffset = len
    const t = setTimeout(() => {
      if (ref.current) {
        ref.current.style.transition = 'stroke-dashoffset 600ms var(--ease-out)'
        ref.current.style.strokeDashoffset = 0
      }
    }, 50)
    return () => clearTimeout(t)
  }, [len, reduced])

  return (
    <line
      ref={ref}
      x1={x1} y1={y1} x2={x2} y2={y2}
      stroke={done ? 'var(--sceptre)' : 'var(--border-strong)'}
      strokeWidth="3"
      strokeDasharray={len}
      strokeDashoffset={reduced ? 0 : len}
      strokeLinecap="round"
    />
  )
}

// ---------------------------------------------------------------------------
// LessonNode
// ---------------------------------------------------------------------------
function LessonNode({ lecon, index, reduced, seenDone }) {
  const navigate  = useNavigate()
  const isDone    = lecon.statut === 'TERMINE'
  const isActive  = lecon.statut === 'DEBLOQUE'
  const isLocked  = lecon.statut === 'VERROUILLE'
  const iconKey   = spriteForLecon(lecon.titre)
  const iconEntry = manifest[iconKey]
  const delay     = reduced ? 0 : index * 60

  return (
    <div
      className="lesson-node-wrap learn-enter"
      style={{ animationDelay: `${delay}ms` }}
    >
      {isActive && <div className="node-bubble" aria-hidden="true">Commencer</div>}

      <button
        type="button"
        className={`lesson-node${isDone ? ' is-done' : isActive ? ' is-active' : ' is-locked'}`}
        onClick={() => isActive && navigate(`/learn/lesson/${lecon.id}`)}
        aria-label={`${lecon.titre}${isDone ? ' (terminé)' : isLocked ? ' (verrouillé)' : ''}`}
        disabled={isLocked}
        tabIndex={isLocked ? -1 : 0}
      >
        {isActive && <span className="node-pulse" aria-hidden="true" />}

        {isDone ? (
          <Check size={26} color="var(--cream)" aria-hidden="true" />
        ) : isLocked ? (
          <Lock size={22} aria-hidden="true" />
        ) : iconEntry ? (
          <img src={iconEntry.src} alt="" width={36} height={36} style={{ objectFit: 'contain' }} />
        ) : null}

        {isDone && seenDone && (
          <span className="node-star" aria-hidden="true">★</span>
        )}
      </button>

      <span className="node-title">{lecon.titre}</span>
    </div>
  )
}

// ---------------------------------------------------------------------------
// BadgeNode
// ---------------------------------------------------------------------------
function BadgeNode({ badgeCode, progression }) {
  const spriteKey   = BADGE_SPRITE[badgeCode]
  const unlocked    = progression >= 100
  const badgeEntry  = manifest[spriteKey]
  const framesCount = badgeEntry?.frames ?? 1

  return (
    <div className={`badge-node${unlocked ? ' is-unlocked' : ''} learn-enter`}>
      {spriteKey ? (
        <SpriteAnimation
          sprite={spriteKey}
          mode={unlocked ? 'once' : 'hold'}
          frame={unlocked ? undefined : framesCount - 1}
          size={72}
          alt={unlocked ? 'Badge obtenu' : 'Badge verrouillé'}
        />
      ) : (
        <div style={{ width: 72, height: 72, borderRadius: '50%', background: 'var(--surface-alt)' }} />
      )}
      <span className="badge-label">{unlocked ? 'Badge obtenu !' : 'Badge à débloquer'}</span>
    </div>
  )
}

// ---------------------------------------------------------------------------
// PathMap
// ---------------------------------------------------------------------------
export default function PathMap({ lecons, badgeCode, progressionPct }) {
  const reduced = useReducedMotion()
  const nodes   = lecons?.lecons ?? []

  // Snapshot which lesson IDs were DONE when this component first mounts.
  // Stored in state (initialised lazily from props) so it is never read from
  // a ref during render.
  const [seenDone] = useState(
    () => new Set(nodes.filter(l => l.statut === 'TERMINE').map(l => l.id)),
  )

  if (!nodes.length) return null

  // Build rows of COLS nodes each (alternating left/right direction).
  const rows = []
  for (let i = 0; i < nodes.length; i += COLS) {
    rows.push(nodes.slice(i, i + COLS))
  }

  // Compute connector endpoints from constants — fully deterministic, no DOM.
  const totalW  = (COLS - 1) * H_GAP + NODE_SIZE
  const centers = []
  rows.forEach((row, ri) => {
    const leftToRight = ri % 2 === 0
    row.forEach((_, ci) => {
      const col = leftToRight ? ci : (row.length - 1 - ci)
      centers.push({
        x: col * H_GAP + NODE_SIZE / 2,
        y: ri  * V_GAP + NODE_SIZE / 2,
      })
    })
  })

  const svgH = rows.length * V_GAP + NODE_SIZE
  const svgW = totalW + NODE_SIZE

  return (
    <div className="path-map" aria-label="Carte des leçons">
      {/* SVG connector layer */}
      <svg
        width={svgW}
        height={svgH}
        className="path-connector"
        aria-hidden="true"
        style={{
          position: 'absolute',
          top: 0,
          left: '50%',
          transform: `translateX(-${svgW / 2}px)`,
          pointerEvents: 'none',
        }}
      >
        {centers.map((c, i) => {
          if (i === 0) return null
          const prev = centers[i - 1]
          const done = nodes[i - 1]?.statut === 'TERMINE'
          return (
            <Connector
              key={i}
              x1={prev.x} y1={prev.y}
              x2={c.x}    y2={c.y}
              done={done}
              reduced={reduced}
            />
          )
        })}
      </svg>

      {/* Node rows */}
      <div style={{ position: 'relative', zIndex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: `${V_GAP - NODE_SIZE}px` }}>
        {rows.map((row, ri) => {
          const leftToRight = ri % 2 === 0
          return (
            <div
              key={ri}
              className={`path-row row-${leftToRight ? 'right' : 'left'}`}
              style={{ gap: `${H_GAP - NODE_SIZE}px` }}
            >
              {row.map((lecon, ci) => {
                const globalIdx = ri * COLS + ci
                return (
                  <LessonNode
                    key={lecon.id}
                    lecon={lecon}
                    index={globalIdx}
                    reduced={reduced}
                    seenDone={seenDone.has(lecon.id)}
                  />
                )
              })}
            </div>
          )
        })}

        {badgeCode && (
          <BadgeNode
            badgeCode={badgeCode}
            progression={progressionPct}
          />
        )}
      </div>
    </div>
  )
}
