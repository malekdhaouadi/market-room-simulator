/**
 * /learn – Formation page.
 * Sections: LevelHeader, ParcoursTabs + GameMap, CapitalVault, quiz CTA.
 */
import { useEffect } from 'react'
import { GraduationCap, Lock } from 'lucide-react'
import { Link } from 'react-router-dom'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import useLearnData from './learn/useLearnData'
import LevelHeader from './learn/LevelHeader'
import ParcoursTabs from './learn/ParcoursTabs'
import GameMap from './learn/GameMap'
import CapitalVault from './learn/CapitalVault'
import './learn.css'

function StaggerWrap({ delay = 0, children }) {
  return (
    <div className="learn-enter" style={{ animationDelay: `${delay}ms` }}>
      {children}
    </div>
  )
}

export default function Learn() {
  const {
    progress, lecons, apports, parcours,
    loading, error,
    switchParcours, refetch,
  } = useLearnData()

  // On first mount, start at the parcours matching the user's niveau
  useEffect(() => {
    if (!progress?.niveau) return
    // Only auto-switch on the very first time progress loads (parcours is still 'DEBUTANT')
    // If the user has manually navigated to a different tab, the parcours won't be 'DEBUTANT'
    // — we don't override it.
    if (parcours === 'DEBUTANT' && progress.niveau !== 'DEBUTANT') {
      switchParcours(progress.niveau)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [progress?.niveau])

  // ── Loading ──────────────────────────────────────────────────────
  if (loading && !progress) {
    return (
      <div style={{ display: 'grid', gap: 14 }}>
        <div className="card" style={{ padding: 20 }}><Skeleton lines={3} /></div>
        <div className="card" style={{ padding: 20 }}><Skeleton lines={6} /></div>
        <div className="card" style={{ padding: 20 }}><Skeleton lines={4} /></div>
      </div>
    )
  }

  // ── Error ────────────────────────────────────────────────────────
  if (error && !progress) {
    return <ErrorState message={error} onRetry={refetch} />
  }

  const badgeCode       = lecons?.badge_code ?? null
  const isLockedParcours = lecons?.locked === true

  async function handleClaimed() {
    await refetch()
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>

      {/* 1. Level header */}
      {progress && (
        <StaggerWrap delay={0}>
          <LevelHeader progress={progress} />
        </StaggerWrap>
      )}

      {/* Quiz CTA */}
      {progress && !progress.quiz_fait && (
        <StaggerWrap delay={60}>
          <div className="card quiz-cta">
            <GraduationCap size={22} aria-hidden="true" color="var(--cerulean)" />
            <p>
              Commence par passer le{' '}
              <Link to="/onboarding">quiz de placement</Link>{' '}
              pour trouver ton niveau et débloquer ton parcours.
            </p>
          </div>
        </StaggerWrap>
      )}

      {/* 2. Parcours tabs */}
      {progress && (
        <StaggerWrap delay={120}>
          <ParcoursTabs
            parcours={parcours}
            onChange={switchParcours}
            progress={progress}
          />
        </StaggerWrap>
      )}

      {/* 3. Game map */}
      <StaggerWrap delay={180}>
        <div className="card" style={{ padding: '12px 16px 20px', minHeight: 240, overflow: 'hidden' }}>
          {loading ? (
            <Skeleton lines={5} />
          ) : isLockedParcours ? (
            <div className="state-box">
              <Lock size={20} aria-hidden="true" />
              <strong>Parcours verrouillé</strong>
              <p>Termine le parcours précédent pour débloquer celui-ci.</p>
            </div>
          ) : lecons?.lecons?.length ? (
            <GameMap
              lecons={lecons}
              parcours={parcours}
              badgeCode={badgeCode}
            />
          ) : (
            <div className="state-box">
              <p>Aucune leçon disponible pour ce parcours.</p>
            </div>
          )}
        </div>
      </StaggerWrap>

      {/* 4. Capital vault */}
      {apports?.length > 0 && (
        <StaggerWrap delay={240}>
          <CapitalVault apports={apports} onClaimed={handleClaimed} />
        </StaggerWrap>
      )}

    </div>
  )
}
