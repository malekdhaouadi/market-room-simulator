import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import { formatNumber, formatPct } from '../../utils/format'

export default function RiskSummary({ resource, onRetry }) {
  return (
    <Card title="Résumé du risque">
      {resource.loading && <Skeleton lines={8} />}
      {resource.error && <ErrorState message={resource.error} onRetry={onRetry} />}
      {!resource.loading && !resource.error && !resource.data && (
        <EmptyState title="Aucune métrique disponible" />
      )}
      {!resource.loading && !resource.error && resource.data && (
        <RiskMetrics metrics={resource.data} />
      )}
    </Card>
  )
}

function RiskMetrics({ metrics }) {
  const concentrated = metrics.concentration_hhi > 0.5
  return (
    <>
      <dl className="risk-metrics">
        <div>
          <dt>Volatilité annualisée</dt>
          <dd className="num">{formatPct(metrics.volatilite_annualisee, 2, false)}</dd>
        </div>
        <div>
          <dt>VaR <span className="num">95</span> %</dt>
          <dd><Pnl value={metrics.var_95_pct} percent /></dd>
          <small className="risk-amount">
            Montant : <Pnl value={-Math.abs(metrics.var_95_montant)} currency="EUR" />
          </small>
        </div>
        <div>
          <dt>Drawdown maximal</dt>
          <dd><Pnl value={metrics.drawdown_max_pct} percent /></dd>
        </div>
        <div>
          <dt>Concentration HHI</dt>
          <dd className="num">{formatNumber(metrics.concentration_hhi, 3)}</dd>
        </div>
      </dl>
      <p className={`risk-interpretation${concentrated ? ' is-concentrated' : ''}`}>
        {concentrated
          ? <>Portefeuille concentré (HHI &gt; <span className="num">0,5</span>).</>
          : <>Concentration du portefeuille inférieure ou égale à <span className="num">0,5</span>.</>}
      </p>
      {metrics.avertissement && <p className="risk-warning num">{metrics.avertissement}</p>}
      <p className="risk-period">
        Fenêtre analysée : <span className="num">{formatNumber(metrics.periode_jours, 0)}</span> jours
      </p>
    </>
  )
}
