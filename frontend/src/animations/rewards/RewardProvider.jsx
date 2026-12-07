/**
 * RewardProvider + useRewards
 *
 * celebrate({ type, ...payload }) enqueues a reward.
 * Types: "badge" | "capital" | "streak" | "rank" | "xp"
 * Rewards are shown one at a time (FIFO). Modals are React.lazy.
 */
import { lazy, Suspense, useCallback, useMemo, useState } from 'react'
import RewardContext from './reward-context'

const BadgeModal   = lazy(() => import('./BadgeModal'))
const CapitalModal = lazy(() => import('./CapitalModal'))
const StreakModal   = lazy(() => import('./StreakModal'))
const RankModal    = lazy(() => import('./RankModal'))
const XpToast      = lazy(() => import('./XpToast'))

let _nextId = 1

export function RewardProvider({ children }) {
  const [queue, setQueue] = useState([])

  const celebrate = useCallback((payload) => {
    setQueue((prev) => [...prev, { ...payload, _id: _nextId++ }])
  }, [])

  // The current reward is always the first item in the queue
  const current = queue[0] ?? null

  const advance = useCallback(() => {
    setQueue((prev) => prev.slice(1))
  }, [])

  const value = useMemo(() => ({ celebrate }), [celebrate])

  return (
    <RewardContext.Provider value={value}>
      {children}
      {current && (
        <Suspense fallback={null}>
          <RewardSwitch reward={current} onClose={advance} />
        </Suspense>
      )}
    </RewardContext.Provider>
  )
}

function RewardSwitch({ reward, onClose }) {
  const { type, _id, ...rest } = reward

  if (type === 'badge')   return <BadgeModal   key={_id} {...rest} onClose={onClose} />
  if (type === 'capital') return <CapitalModal key={_id} {...rest} onClose={onClose} />
  if (type === 'streak')  return <StreakModal  key={_id} {...rest} onClose={onClose} />
  if (type === 'rank')    return <RankModal    key={_id} {...rest} onClose={onClose} />
  if (type === 'xp')      return <XpToast     key={_id} {...rest} onDone={onClose} />
  return null
}
