import { formatMoney } from '../../utils/format'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import StatCard from '../../components/ui/StatCard'

export default function PortfolioStats({ resource, onRetry }) {
  if (resource.loading) {
    return (
      <div className="dashboard-stats">
        {Array.from({ length: 4 }, (_, index) => (
          <Card className="stat-skeleton" key={index}>
            <Skeleton lines={2} />
          </Card>
        ))}
      </div>
    )
  }

  if (resource.error) {
    return <ErrorState message={resource.error} onRetry={onRetry} />
  }

  if (!resource.data) {
    return <EmptyState title="Portefeuille indisponible" action={(
      <button className="btn btn-ghost" type="button" onClick={onRetry}>Réessayer</button>
    )} />
  }

  const portfolio = resource.data
  return (
    <div className="dashboard-stats">
      <StatCard
        hero
        label="Valeur totale"
        value={formatMoney(portfolio.valeur_totale, 'EUR')}
        variation={portfolio.plus_value_totale}
        variationLabel="Performance"
      />
      <StatCard
        label="Liquidités disponibles"
        value={formatMoney(portfolio.solde, 'EUR')}
        description="Prêtes à investir"
      />
      <StatCard
        label="Capital investi"
        value={formatMoney(portfolio.valeur_positions, 'EUR')}
        description={(
          <>Réparti sur <span className="num">{portfolio.nombre_positions_ouvertes}</span> positions</>
        )}
      />
      <StatCard
        label="Plus-value totale"
        value={<Pnl value={portfolio.plus_value_totale} currency="EUR" />}
        variation={portfolio.performance_pct}
        variationPercent
        variationLabel="Performance"
      />
    </div>
  )
}
