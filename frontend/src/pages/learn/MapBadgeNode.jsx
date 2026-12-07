/**
 * MapBadgeNode – the trophy/shield badge at the end of a parcours map.
 * Fires celebrate({type:'badge'}) once when it goes from locked → unlocked.
 * Guards the celebration with localStorage so it only fires once per user.
 */
import { useEffect, useRef } from 'react'
import SpriteAnimation from '../../animations/SpriteAnimation'
import useRewards from '../../animations/rewards/useRewards'
import manifest from '../../animations/sprites.manifest.json'

const BADGE_SPRITE = {
  DEBUTANT:      'badge-debutant',
  INTERMEDIAIRE: 'badge-intermediaire',
  EXPERT:        'badge-expert',
}

const XP_FOR_BADGE = { DEBUTANT: 50, INTERMEDIAIRE: 100, EXPERT: 200 }

function badgeSeenKey(parcours, userId) {
  return `kairo_badge_map_seen_${parcours}_${userId ?? 'anon'}`
}

export default function MapBadgeNode({ position, parcours, unlocked, userId, reduced }) {
  const { celebrate } = useRewards()
  const spriteRef = useRef(null)
  const firedRef  = useRef(false)
  const spriteKey = BADGE_SPRITE[parcours]
  const entry     = manifest[spriteKey]
  const lastFrame = (entry?.frames ?? 1) - 1

  useEffect(() => {
    if (!unlocked || firedRef.current) return
    const key = badgeSeenKey(parcours, userId)
    if (localStorage.getItem(key)) return   // already celebrated

    firedRef.current = true
    localStorage.setItem(key, '1')

    // Play the badge animation
    if (!reduced) spriteRef.current?.restart()

    celebrate({
      type:  'badge',
      niveau: parcours,
      xp:     XP_FOR_BADGE[parcours] ?? 50,
    })
  }, [unlocked, parcours, userId, reduced, celebrate])

  if (!spriteKey) return null

  const nodeClass = [
    'gm-badge-node',
    unlocked ? 'is-unlocked' : 'is-locked',
  ].join(' ')

  return (
    <div
      className={nodeClass}
      style={{ left: position.left, top: position.top }}
      aria-label={unlocked ? 'Badge obtenu' : 'Badge à débloquer — terminez les 4 niveaux'}
    >
      <div className={unlocked && !reduced ? 'gm-badge-glow' : undefined}>
        <SpriteAnimation
          ref={spriteRef}
          sprite={spriteKey}
          mode={unlocked && !reduced ? 'once' : 'hold'}
          frame={unlocked && !reduced ? undefined : lastFrame}
          size={52}
          alt={unlocked ? 'Badge obtenu' : 'Badge verrouillé'}
        />
      </div>
      <span className="gm-badge-label">
        {unlocked ? 'Badge !' : '0/4'}
      </span>
    </div>
  )
}
