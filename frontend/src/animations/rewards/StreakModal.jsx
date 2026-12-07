import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import SpriteAnimation from '../SpriteAnimation'
import useRewardFocusTrap from './useRewardFocusTrap'
import { streakFrameForDay } from '../spriteConfig'
import './RewardModal.css'

const SKIP_DELAY = 600

export default function StreakModal({ jours, onClose }) {
  const panelRef = useRef(null)
  const spriteRef = useRef(null)
  const [skipVisible, setSkipVisible] = useState(false)
  const [animDone, setAnimDone] = useState(false)

  useRewardFocusTrap(panelRef, { onEscape: onClose })

  useEffect(() => {
    const t = setTimeout(() => setSkipVisible(true), SKIP_DELAY)
    return () => clearTimeout(t)
  }, [])

  function handleIgniteDone() {
    const targetFrame = streakFrameForDay(jours)
    spriteRef.current?.goTo(targetFrame)
    setAnimDone(true)
  }

  function jumpToEnd() {
    const targetFrame = streakFrameForDay(jours)
    spriteRef.current?.goTo(targetFrame)
    setAnimDone(true)
  }

  return createPortal(
    <div className="reward-backdrop" role="dialog" aria-modal="true" aria-labelledby="streak-reward-title">
      <div ref={panelRef} className="reward-panel" tabIndex={-1}>
        <div aria-live="assertive" aria-atomic="true" className="visually-hidden">
          {animDone ? `Série de ${jours} jours d'affilée` : ''}
        </div>

        <SpriteAnimation
          ref={spriteRef}
          sprite="streak"
          mode="once"
          fps={Math.round(1000 / 110)}
          startFrame={0}
          endFrame={7}
          size={180}
          alt={`Série de ${jours} jours`}
          onComplete={handleIgniteDone}
        />

        <p id="streak-reward-title" className="reward-title" aria-label={`${jours} jours d'affilée`}>
          <span className="num" style={{ fontSize: 'clamp(40px, 8vw, 56px)' }}>
            {jours}
          </span>
          {' '}jours d&apos;affilée
        </p>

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
