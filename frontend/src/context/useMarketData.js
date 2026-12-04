import { useContext } from 'react'
import MarketDataContext from './market-data-context'

export default function useMarketData() {
  const context = useContext(MarketDataContext)
  if (!context) throw new Error('useMarketData doit être utilisé dans MarketDataProvider')
  return context
}
