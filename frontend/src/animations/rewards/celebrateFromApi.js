/**
 * celebrateFromApi(celebrate, type, response, userId?)
 *
 * Maps raw API responses to celebrate() calls.
 * `celebrate` is the function from useRewards().
 *
 * Supported type strings:
 *
 *   "lesson_complete"   response = { xp_reward, nouveaux_badges? }
 *                       (the object returned by POST /gamification/lecons/:id/complete)
 *
 *   "badge_claim"       response = BadgeClaimResponse
 *                       { code, nom, xp_gagne, message }
 *
 *   "apport_redeem"     response = ApportRedeemResponse
 *                       { code, montant, nouveau_solde, message }
 *
 *   "progress"          response = ProgressResponse
 *                       { serie_actuelle, xp_total, xp_rang, ... }
 *                       userId is required; uses localStorage key
 *                       "kairo_streak_seen_{userId}" to celebrate at most once
 *                       per day when serie_actuelle increased.
 *
 * Unknown types are silently ignored.
 */

const STREAK_KEY = (userId) => `kairo_streak_seen_${userId}`

export default function celebrateFromApi(celebrate, type, response, userId) {
  if (!response) return

  if (type === 'lesson_complete') {
    // Award XP for the lesson itself
    if (response.xp_reward > 0) {
      celebrate({ type: 'xp', xp: response.xp_reward, source: 'Leçon terminée' })
    }
    // Fire a badge modal for each newly earned badge
    const badges = response.nouveaux_badges ?? []
    for (const badge of badges) {
      // badge.code is DEBUTANT | INTERMEDIAIRE | EXPERT
      celebrate({ type: 'badge', niveau: badge.code, xp: badge.xp_reward ?? 0 })
    }
    return
  }

  if (type === 'badge_claim') {
    // response = BadgeClaimResponse
    celebrate({
      type: 'badge',
      niveau: response.code,  // DEBUTANT | INTERMEDIAIRE | EXPERT
      xp: response.xp_gagne ?? 0,
    })
    return
  }

  if (type === 'apport_redeem') {
    // response = ApportRedeemResponse
    celebrate({
      type: 'capital',
      montant: response.montant,
      nouveau_solde: response.nouveau_solde,
      motif: response.message ?? null,
    })
    return
  }

  if (type === 'progress') {
    // response = ProgressResponse
    // Celebrate streak increase once per day per user
    const serie = response.serie_actuelle ?? 0
    if (serie > 0 && userId != null) {
      const key = STREAK_KEY(userId)
      const stored = localStorage.getItem(key)
      const today = new Date().toISOString().slice(0, 10) // YYYY-MM-DD

      let shouldCelebrate = false
      if (!stored) {
        shouldCelebrate = true
      } else {
        try {
          const { date, jours } = JSON.parse(stored)
          if (date !== today && serie > jours) {
            shouldCelebrate = true
          }
        } catch {
          shouldCelebrate = true
        }
      }

      if (shouldCelebrate) {
        localStorage.setItem(key, JSON.stringify({ date: today, jours: serie }))
        celebrate({ type: 'streak', jours: serie })
      }
    }

    // Celebrate rank change — compare with stored rank
    const rang = response.xp_rang
    if (rang && userId != null) {
      const rankKey = `kairo_rank_seen_${userId}`
      const prevRang = localStorage.getItem(rankKey)
      if (prevRang !== rang) {
        localStorage.setItem(rankKey, rang)
        // Don't fire on the very first time (no prev rank stored means new user)
        if (prevRang !== null) {
          celebrate({ type: 'rank', rang })
        }
      }
    }
    return
  }
}
