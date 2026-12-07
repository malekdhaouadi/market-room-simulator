import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import SpriteAnimation from '../SpriteAnimation'
import CountUp from '../CountUp'
import Confetti from '../Confetti'
import useReducedMotion from '../useReducedMotion'
import useRewardFocusTrap from './useRewardFocusTrap'
import spriteConfig from '../spriteConfig'
import './RewardModal.css'

const SKIP_DELAY = 600

export default function CapitalModal({ montant, nouveau_solde, motif, onClose }) {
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
    spriteRef.current?.goTo(8)
    setAnimDone(true)
  }

  const cfg = spriteConfig['capital-chest']

  return createPortal(
    <div className="reward-backdrop" role="dialog" aria-modal="true" aria-labelledby="capital-reward-title">
      <div ref={panelRef} className="reward-panel" tabIndex={-1}>
        <div aria-live="assertive" aria-atomic="true" className="visually-hidden">
          {animDone ? `Capital débloqué : ${montant != null ? montant + ' €' : ''}` : ''}
        </div>

        <SpriteAnimation
          ref={spriteRef}
          sprite="capital-chest"
          mode={cfg?.mode ?? 'hold'}
          frameDurations={cfg?.frameDurations}
          size={180}
          alt="Coffre capital débloqué"
          onComplete={handleComplete}
        />

        <p id="capital-reward-title" className="reward-title">
          CAPITAL DÉBLOQUÉ
        </p>

        {motif && <p className="reward-subtitle">{motif}</p>}

        {montant != null && (
          <p className="reward-amount">
            +<CountUp to={montant} from={0} currency="EUR" />
          </p>
        )}

        {nouveau_solde != null && (
          <p className="reward-subtitle">
            Nouveau capital virtuel :{' '}
            <CountUp to={nouveau_solde} from={nouveau_solde - (montant ?? 0)} currency="EUR" />
          </p>
        )}

        {confettiOrigin && <Confetti origin={confettiOrigin} count={reduced ? 0 : 40} />}

        <div className="reward-actions">
          <button type="button" className="reward-btn-primary" onClick={onClose}>
            Continuer
          </button>
          {skipVisible && !animDone && (
            <button type="button" className="reward-skip" onClick={jumpToEnd}>
              Passer l'animation
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body,
  )
}
