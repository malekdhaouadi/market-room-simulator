import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import SpriteAnimation from '../SpriteAnimation'
import CountUp from '../CountUp'
import Confetti from '../Confetti'
import useReducedMotion from '../useReducedMotion'
import useRewardFocusTrap from './useRewardFocusTrap'
import spriteConfig from '../spriteConfig'
import './RewardModal.css'

const NIVEAU_LABELS = {
  DEBUTANT:      'Niveau Débutant',
  INTERMEDIAIRE: 'Niveau Intermédiaire',
  EXPERT:        'Niveau Expert',
}

const SPRITE_KEY = {
  DEBUTANT:      'badge-debutant',
  INTERMEDIAIRE: 'badge-intermediaire',
  EXPERT:        'badge-expert',
}

const SKIP_DELAY = 600

export default function BadgeModal({ niveau, xp = 0, onClose }) {
  const reduced = useReducedMotion()
  const panelRef = useRef(null)
  const spriteRef = useRef(null)
  const [skipVisible, setSkipVisible] = useState(false)
  const [confettiOrigin, setConfettiOrigin] = useState(null)
  const [animDone, setAnimDone] = useState(false)

  useRewardFocusTrap(panelRef, { onEscape: onClose })

  useEffect(() => {
    const t = setTimeout(() => setSkipVisible(true), SKIP_DELAY)
    return () => clearTimeout(t)
  }, [])

  function handleComplete() {
    setAnimDone(true)
    if (panelRef.current) {
      const rect = panelRef.current.getBoundingClientRect()
      setConfettiOrigin({ x: rect.left + rect.width / 2, y: rect.top + rect.height / 3 })
    }
  }

  function jumpToEnd() {
    // frameDurations.length - 1 is always defined because cfg always has frameDurations
    const cfg = spriteConfig[SPRITE_KEY[niveau] ?? 'badge-debutant']
    spriteRef.current?.goTo(cfg.frameDurations.length - 1)
    setAnimDone(true)
  }

  const spriteKey = SPRITE_KEY[niveau] ?? 'badge-debutant'
  const cfg = spriteConfig[spriteKey]

  return createPortal(
    <div className="reward-backdrop" role="dialog" aria-modal="true" aria-labelledby="badge-reward-title">
      <div ref={panelRef} className="reward-panel" tabIndex={-1}>
        <div aria-live="assertive" aria-atomic="true" className="visually-hidden">
          {animDone ? `Récompense : ${NIVEAU_LABELS[niveau] ?? niveau}` : ''}
        </div>

        <div className="reward-sprite-wrap reward-sweep">
          <SpriteAnimation
            ref={spriteRef}
            sprite={spriteKey}
            mode={cfg?.mode ?? 'hold'}
            frameDurations={cfg?.frameDurations}
            size={180}
            alt={NIVEAU_LABELS[niveau] ?? niveau}
            onComplete={handleComplete}
          />
        </div>

        <p id="badge-reward-title" className="reward-title">
          {NIVEAU_LABELS[niveau] ?? niveau}
        </p>

        {xp > 0 && (
          <p className="reward-xp">
            +<CountUp to={xp} from={0} digits={0} /> XP
          </p>
        )}

        {confettiOrigin && <Confetti origin={confettiOrigin} count={reduced ? 0 : 40} />}

        <div className="reward-actions">
          <button type="button" className="reward-btn-primary" onClick={onClose}>
            Continuer
          </button>
          {skipVisible && !animDone && (
            <button type="button" className="reward-skip" onClick={jumpToEnd}>
              Passer l&apos;animation
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body,
  )
}
