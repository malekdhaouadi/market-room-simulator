import { useGamification } from '../../context/GamificationContext'
import SpriteAnimation from '../../animations/SpriteAnimation'
import { streakFrameForDay } from '../../animations/spriteConfig'

export default function TopbarChips() {
  const { progress } = useGamification() ?? {}

  if (!progress) return null

  const streakFrame = streakFrameForDay(progress.serie_actuelle)

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      {progress.serie_actuelle > 0 && (
        <span style={{
          display: 'flex',
          alignItems: 'center',
          gap: 4,
          padding: '2px 8px',
          borderRadius: 'var(--radius-ctl)',
          background: 'var(--surface-alt)',
          border: '1px solid var(--border)',
          fontSize: 13,
          fontWeight: 600,
          color: 'var(--soil)',
        }}>
          <SpriteAnimation sprite="streak" mode="hold" frame={streakFrame} size={20} alt="" />
          <span className="num">{progress.serie_actuelle}</span>
        </span>
      )}
      <span style={{
        display: 'flex',
        alignItems: 'center',
        gap: 4,
        padding: '2px 8px',
        borderRadius: 'var(--radius-ctl)',
        background: 'var(--surface-alt)',
        border: '1px solid var(--border)',
        fontSize: 12,
        color: 'var(--text-dim)',
      }}>
        <span>{progress.xp_rang}</span>
        <span aria-hidden="true">·</span>
        <span className="num">{progress.xp_total} XP</span>
      </span>
    </div>
  )
}
