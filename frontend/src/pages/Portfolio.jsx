import { useState } from 'react'
import PortfolioStats from './dashboard/PortfolioStats'
import PositionsSection from './dashboard/PositionsSection'
import usePortfolioPageData from './dashboard/usePortfolioPageData'
import './dashboard/dashboard.css'

export default function Portfolio() {
  const [includeClosed, setIncludeClosed] = useState(false)
  const portfolio = usePortfolioPageData(includeClosed)

  return (
    <div className="dashboard portfolio-page">
      <PortfolioStats resource={portfolio.portfolio} onRetry={portfolio.loadPortfolio} />
      <PositionsSection
        resource={{
          ...portfolio.positions,
          data: portfolio.positions.data || [],
        }}
        includeClosed={includeClosed}
        onIncludeClosedChange={setIncludeClosed}
        onRetry={portfolio.loadPositions}
        onReload={portfolio.reloadAll}
      />
    </div>
  )
}
