import { useEffect, useState } from 'react'
import SpriteAnimation from '../../animations/SpriteAnimation'

export default function AiBrainLoader({ tips = [], intervalMs = 2500 }) {
  const [tipIndex, setTipIndex] = useState(0)

  useEffect(() => {
    if (tips.length <= 1) return undefined
    const id = setInterval(() => {
      setTipIndex((prev) => (prev + 1) % tips.length)
    }, intervalMs)
    return () => clearInterval(id)
  }, [tips.length, intervalMs])

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      gap: 16,
      padding: '32px 0',
    }}>
      <SpriteAnimation
        sprite="ai-brain"
        mode="loop"
        fps={9}
        endFrame={6}
        size={220}
        alt="Chargement de la prédiction…"
      />
      {tips.length > 0 && (
        <p style={{
          fontSize: 13,
          color: 'var(--text-dim)',
          textAlign: 'center',
          maxWidth: 320,
          transition: 'opacity var(--dur-base)',
        }}>
          {tips[tipIndex]}
        </p>
      )}
    </div>
  )
}
