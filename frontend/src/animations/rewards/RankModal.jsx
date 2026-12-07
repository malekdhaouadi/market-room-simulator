import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import useReducedMotion from '../useReducedMotion'
import useRewardFocusTrap from './useRewardFocusTrap'
import manifest from '../sprites.manifest.json'
import './RewardModal.css'

const SKIP_DELAY = 600

const RANG_LABELS = {
  NOVICE:    'Novice',
  ANALYSTE:  'Analyste',
  TRADER:    'Trader',
  STRATEGE:  'Stratège',
}

const RANG_AVATAR = {
  NOVICE:   'avatar-bull',
  ANALYSTE: 'avatar-analyst',
  TRADER:   'avatar-bear',
  STRATEGE: 'avatar-ai',
}

export default function RankModal({ rang, onClose }) {
  const panelRef = useRef(null)
  const [skipVisible, setSkipVisible] = useState(false)
  const reduced = useReducedMotion()

  useRewardFocusTrap(panelRef, { onEscape: onClose })

  useEffect(() => {
    const t = setTimeout(() => setSkipVisible(true), SKIP_DELAY)
    return () => clearTimeout(t)
  }, [])

  const avatarKey = RANG_AVATAR[rang] ?? 'avatar-bull'
  const avatarEntry = manifest[avatarKey]
  const label = RANG_LABELS[rang] ?? rang

  return createPortal(
    <div className="reward-backdrop" role="dialog" aria-modal="true" aria-labelledby="rank-reward-title">
      <div ref={panelRef} className="reward-panel" tabIndex={-1}>
        <div aria-live="assertive" aria-atomic="true" className="visually-hidden">
          {`Nouveau rang : ${label}`}
        </div>

        <div className="reward-sprite-wrap">
          {!reduced && (
            <>
              <div className="rank-ring" aria-hidden="true" />
              <div className="rank-ring" aria-hidden="true" />
              <div className="rank-ring" aria-hidden="true" />
            </>
          )}
          {avatarEntry && (
            <img
              src={avatarEntry.src}
              width={160}
              height={160}
              alt={label}
              style={{ borderRadius: '50%', objectFit: 'contain' }}
            />
          )}
        </div>

        <p id="rank-reward-title" className="reward-title">{label}</p>
        <p className="reward-subtitle">Votre nouveau rang</p>

        <div className="reward-actions">
          <button type="button" className="reward-btn-primary" onClick={onClose}>
            Continuer
          </button>
          {skipVisible && (
            <button type="button" className="reward-skip" onClick={onClose}>
              Passer l'animation
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body,
  )
}
