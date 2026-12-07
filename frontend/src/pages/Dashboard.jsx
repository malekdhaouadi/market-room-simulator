import { useState } from 'react'
import useAuth from '../context/useAuth'
import AssetAllocationChart from './dashboard/PositionWeightChart'
import OpenPositions from './dashboard/OpenPositions'
import ParcoursCard from './dashboard/ParcoursCard'
import PortfolioHistoryChart from './dashboard/PortfolioHistoryChart'
import PortfolioStats from './dashboard/PortfolioStats'
import RecentOrders from './dashboard/RecentOrders'
import RiskSummary from './dashboard/RiskSummary'
import useDashboardData from './dashboard/useDashboardData'
import './dashboard/dashboard.css'

export default function Dashboard() {
  const [period, setPeriod] = useState('3mo')
  const dashboard = useDashboardData(period)
  const { user } = useAuth()
  const hour = Number(new Intl.DateTimeFormat('fr-FR', {
    timeZone: 'Europe/Paris',
    hour: '2-digit',
    hourCycle: 'h23',
  }).format(new Date()))
  const greeting = hour >= 18 ? 'Bonsoir' : 'Bonjour'
  const firstName = user?.nom?.trim().split(/\s+/)[0]

  return (
    <div className="dashboard">
      <section className="dashboard-welcome">
        <h2>{greeting}{firstName ? `, ${firstName}` : ''}</h2>
        <p>Voici ce qui se passe sur vos investissements aujourd'hui.</p>
      </section>
      <PortfolioStats resource={dashboard.portfolio} onRetry={dashboard.loadPortfolio} />
      <PortfolioHistoryChart
        resource={dashboard.history}
        period={period}
        onPeriodChange={setPeriod}
        capitalInitial={dashboard.portfolio.data?.capital_initial}
        onRetry={dashboard.loadHistory}
      />
      <div className="dashboard-market-row">
        <AssetAllocationChart resource={dashboard.portfolio} onRetry={dashboard.loadPortfolio} />
        <RiskSummary resource={dashboard.risk} onRetry={dashboard.loadRisk} />
      </div>
      <div className="dashboard-bottom-row">
        <RecentOrders resource={dashboard.orders} onRetry={dashboard.loadOrders} />
        <OpenPositions resource={dashboard.portfolio} onRetry={dashboard.loadPortfolio} />
      </div>
      <ParcoursCard />
    </div>
  )
}
