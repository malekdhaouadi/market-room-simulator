/**
 * LevelHeader – badge, avatar, XP bar, streak widget.
 *
 * Badge mapping (niveau → sprite):
 *   DEBUTANT      → badge-debutant      (3×3 sheet, 9 frames)
 *   INTERMEDIAIRE → badge-intermediaire (3×3 sheet, 9 frames)
 *   EXPERT        → badge-expert        (3×3 sheet, 9 frames)
 */
import { useEffect, useRef, useState } from 'react'
import SpriteAnimation from '../../animations/SpriteAnimation'
import { streakFrameForDay } from '../../animations/spriteConfig'
import useReducedMotion from '../../animations/useReducedMotion'
import useAuth from '../../context/useAuth'
import manifest from '../../animations/sprites.manifest.json'

const BADGE_SPRITE = {
  DEBUTANT:      'badge-debutant',
  INTERMEDIAIRE: 'badge-intermediaire',
  EXPERT:        'badge-expert',
}
const NIVEAU_LABELS = {
  DEBUTANT:      'Niveau Débutant',
  INTERMEDIAIRE: 'Niveau Intermédiaire',
  EXPERT:        'Niveau Expert',
}

function XpBar({ xp, debut, next }) {
  const reduced = useReducedMotion()

  // Compute the target percentage at render time (no setState needed for the value).
  const target = next == null
    ? 100
    : next > debut
      ? Math.min(100, ((xp - debut) / (next - debut)) * 100)
      : 100

  // `armed` goes true after a 60 ms delay so the CSS transition fires from 0.
  const [armed, setArmed] = useState(false)

  useEffect(() => {
    const t = setTimeout(() => setArmed(true), 60)
    return () => clearTimeout(t)
  }, [xp, debut, next])

  if (next == null) return null

  const displayWidth = reduced ? target : (armed ? target : 0)

  return (
    <div
      className="xp-bar-track"
      role="progressbar"
      aria-label="Progression vers le prochain rang"
      aria-valuenow={xp}
      aria-valuemin={debut}
      aria-valuemax={next}
    >
      <div className="xp-bar-fill" style={{ width: `${displayWidth}%` }} />
      {!reduced && <div className="xp-bar-shine" />}
    </div>
  )
}

function StreakWidget({ serie }) {
  const streakRef = useRef(null)
  const [playing, setPlaying] = useState(false)
  const frame = streakFrameForDay(serie)

  function handleClick() {
    if (!streakRef.current) return
    setPlaying(true)
    streakRef.current.restart()
    setTimeout(() => {
      streakRef.current?.goTo(frame)
      setPlaying(false)
    }, 920)
  }

  return (
    <button
      type="button"
      className="streak-widget"
      onClick={handleClick}
      title="Cliquer pour rejouer l'animation"
      aria-label={`${serie} jour${serie !== 1 ? 's' : ''} d'affilée`}
    >
      <SpriteAnimation
        ref={streakRef}
        sprite="streak"
        mode="hold"
        frame={playing ? undefined : frame}
        fps={9}
        size={48}
        alt=""
      />
      <span className="streak-count num">{serie}</span>
      <span className="streak-label">jours</span>
    </button>
  )
}

export default function LevelHeader({ progress }) {
  const { user } = useAuth()
  const { niveau, xp_total, xp_rang, xp_debut_rang, xp_rang_suivant,
          rang_suivant, serie_actuelle } = progress

  // niveau is "DEBUTANT" | "INTERMEDIAIRE" | "EXPERT" — matches BADGE_SPRITE keys exactly.
  const badgeSprite = BADGE_SPRITE[niveau] ?? 'badge-debutant'
  const badgeEntry  = manifest[badgeSprite]
  const badgeFrames = badgeEntry?.frames ?? 1
  const lastFrame   = badgeFrames - 1

  // Use auth user.id (not progress.id which doesn't exist) to look up avatar
  const avatarKey   = user?.id ? (localStorage.getItem(`kairo_avatar_${user.id}`) ?? 'avatar-ai') : 'avatar-ai'
  const avatarEntry = manifest[avatarKey]

  return (
    <div className="card lh-card">
      <div className="lh-badge">
        <SpriteAnimation
          sprite={badgeSprite}
          frame={lastFrame}
          size={80}
          alt={NIVEAU_LABELS[niveau] ?? niveau}
        />
      </div>

      <div className="lh-info">
        <span style={{ fontSize: 13, fontWeight: 600 }}>{NIVEAU_LABELS[niveau] ?? niveau}</span>
        <div>
          <div className="lh-rang">Rang</div>
          <div className="lh-rang-label">{xp_rang}</div>
        </div>
        <div className="lh-xp-row">
          <XpBar xp={xp_total} debut={xp_debut_rang} next={xp_rang_suivant} />
          <span className="num" style={{ fontSize: 12 }}>
            {xp_total}
            {xp_rang_suivant != null ? ` / ${xp_rang_suivant} XP` : ' XP'}
          </span>
        </div>
        {rang_suivant && (
          <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>
            Prochain rang&nbsp;: {rang_suivant}
          </span>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        {avatarEntry && (
          <img
            src={avatarEntry.src}
            alt="Votre avatar"
            className="lh-avatar"
            width={56}
            height={56}
            style={{ objectFit: 'contain' }}
          />
        )}
        <StreakWidget serie={serie_actuelle ?? 0} />
      </div>
    </div>
  )
}
