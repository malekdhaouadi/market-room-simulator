import { useContext } from 'react'
import RewardContext from './reward-context'

export default function useRewards() {
  const ctx = useContext(RewardContext)
  if (!ctx) throw new Error('useRewards doit être utilisé dans RewardProvider')
  return ctx
}
