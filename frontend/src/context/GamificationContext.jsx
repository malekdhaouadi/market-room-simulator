import { useCallback, useContext, useEffect, useState } from 'react'
import { getProgress, PROGRESS_CHANGED } from '../api/gamification'
import useRewards from '../animations/rewards/useRewards'
import useAuth from './useAuth'
import GamificationContext from './gamification-context'

function todayString() {
  return new Date().toISOString().slice(0, 10)
}

export function GamificationProvider({ children }) {
  const { user, token } = useAuth()
  const { celebrate } = useRewards()
  const [progress, setProgress] = useState(null)

  // Pas de gamification pour l'administrateur (ni série, ni rang)
  const isAdmin = user?.role === 'ADMINISTRATEUR'

  const refreshProgress = useCallback(() => {
    if (!token || isAdmin) return
    getProgress().then(
      (data) => { setProgress(data) },
      () => { setProgress(null) },
    )
  }, [token, isAdmin])

  // Rafraîchit l'XP de l'en-tête après un quiz, une leçon ou un apport débloqué
  useEffect(() => {
    window.addEventListener(PROGRESS_CHANGED, refreshProgress)
    return () => window.removeEventListener(PROGRESS_CHANGED, refreshProgress)
  }, [refreshProgress])

  useEffect(() => {
    if (!token || !user?.id || isAdmin) return undefined
    let cancelled = false

    getProgress().then(
      (data) => {
        if (cancelled) return

        setProgress(data)

        // Streak check
        const today = todayString()
        if (data.serie_actuelle > 0) {
          const streakKey = `kairo_streak_seen_${user.id}`
          let stored = null
          try {
            stored = JSON.parse(localStorage.getItem(streakKey))
          } catch {
            stored = null
          }
          const shouldCelebrate =
            !stored ||
            stored.date !== today ||
            stored.jours < data.serie_actuelle

          if (shouldCelebrate) {
            celebrate({ type: 'streak', jours: data.serie_actuelle })
            try {
              localStorage.setItem(streakKey, JSON.stringify({ date: today, jours: data.serie_actuelle }))
            } catch {
              // storage unavailable
            }
          }
        }

        // Rank check
        const rankKey = `kairo_rank_seen_${user.id}`
        const storedRank = localStorage.getItem(rankKey)
        if (storedRank !== null && storedRank !== data.xp_rang) {
          celebrate({ type: 'rank', rang: data.xp_rang })
        }
        try {
          localStorage.setItem(rankKey, data.xp_rang)
        } catch {
          // storage unavailable
        }
      },
      () => {
        if (!cancelled) setProgress(null)
      },
    )

    return () => {
      cancelled = true
    }
  }, [token, user?.id, isAdmin, celebrate])

  return (
    <GamificationContext.Provider value={{ progress, refreshProgress }}>
      {children}
    </GamificationContext.Provider>
  )
}

export function useGamification() {
  return useContext(GamificationContext)
}
