import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import CountUp from '../CountUp'
import './RewardModal.css'

export default function XpToast({ xp, source, onDone }) {
  const [visible, setVisible] = useState(true)

  useEffect(() => {
    const t = setTimeout(() => {
      setVisible(false)
      onDone?.()
    }, 2200)
    return () => clearTimeout(t)
  }, [onDone])

  if (!visible) return null

  return createPortal(
    <div className="xp-toast" aria-live="polite" aria-atomic="true" role="status">
      +<CountUp to={xp} from={0} digits={0} /> XP
      {source && <span style={{ opacity: 0.65, fontSize: '11px' }}>{source}</span>}
    </div>,
    document.body,
  )
}
