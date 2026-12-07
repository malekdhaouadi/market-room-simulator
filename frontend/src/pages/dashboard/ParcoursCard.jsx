import { Link } from 'react-router-dom'
import { useGamification } from '../../context/GamificationContext'
import SpriteAnimation from '../../animations/SpriteAnimation'
import { streakFrameForDay } from '../../animations/spriteConfig'
import Card from '../../components/ui/Card'
import Skeleton from '../../components/ui/Skeleton'

export default function ParcoursCard() {
  const { progress } = useGamification() ?? {}

  if (!progress) {
    return (
      <Card title="Mon parcours">
        <Skeleton lines={3} />
      </Card>
    )
  }

  if (!progress.quiz_fait) {
    return (
      <Card title="Mon parcours">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10, alignItems: 'flex-start' }}>
          <p style={{ fontSize: 14, color: 'var(--text-dim)', margin: 0 }}>
            Commence par le quiz de placement pour personnaliser ton parcours.
          </p>
          <Link to="/onboarding" className="btn btn-primary" style={{ fontSize: 13, padding: '6px 14px' }}>
            Passe le quiz de placement
          </Link>
        </div>
      </Card>
    )
  }

  const progressionPct = progress.parcours_en_cours
    ? (progress.progression_parcours_pct?.[progress.parcours_en_cours] ?? 0)
    : 0
  const streakFrame = streakFrameForDay(progress.serie_actuelle)

  return (
    <Card title="Mon parcours">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {progress.parcours_en_cours && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6, color: 'var(--text-dim)' }}>
              <span>{progress.parcours_en_cours}</span>
              <span className="num">{Math.round(progressionPct)} %</span>
            </div>
            <div style={{ height: 6, borderRadius: 3, background: 'var(--surface-alt)', overflow: 'hidden' }}>
              <div style={{
                height: '100%',
                width: `${Math.min(100, Math.max(0, progressionPct))}%`,
                background: 'var(--sceptre)',
                borderRadius: 3,
                transition: 'width var(--dur-slow) var(--ease-out)',
              }} />
            </div>
          </div>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          {progress.serie_actuelle > 0 && (
            <span style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 13, color: 'var(--soil)' }}>
              <SpriteAnimation sprite="streak" mode="hold" frame={streakFrame} size={22} alt="" />
              <strong className="num">{progress.serie_actuelle}</strong>
              <span style={{ color: 'var(--text-dim)' }}>j. de série</span>
            </span>
          )}
          <span style={{ fontSize: 13, color: 'var(--text-dim)' }}>
            {progress.xp_rang} &middot; <span className="num">{progress.xp_total} XP</span>
          </span>
        </div>

        <Link to="/learn" className="btn btn-primary" style={{ alignSelf: 'flex-start', fontSize: 13, padding: '6px 14px' }}>
          Continuer
        </Link>
      </div>
    </Card>
  )
}
