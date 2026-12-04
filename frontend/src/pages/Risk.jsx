import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import * as riskApi from '../api/risk'
import { extractError } from '../api/errors'
import Badge from '../components/ui/Badge'
import Card from '../components/ui/Card'
import DataTable from '../components/ui/DataTable'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import StatCard from '../components/ui/StatCard'
import { formatMoney, formatNumber, formatPct } from '../utils/format'
import './risk.css'

const initialState = { data: null, loading: true, error: '' }

function riskLevel(volatility) {
  if (volatility < 10) return 'Faible'
  if (volatility < 20) return 'Modéré'
  if (volatility < 30) return 'Élevé'
  return 'Très élevé'
}

function RiskBars({ positions }) {
  const maximum = Math.max(...positions.map((position) => position.contribution_risque_pct), 0)
  return (
    <div className="risk-bars">
      {positions.map((position) => {
        const width = maximum > 0 ? (position.contribution_risque_pct / maximum) * 100 : 0
        return (
          <div className="risk-bar-row" key={position.position_id}>
            <Link to={`/markets/${encodeURIComponent(position.symbole)}`}>{position.symbole}</Link>
            <div className="risk-bar-track" aria-hidden="true">
              <span style={{ width: `${width}%` }} />
            </div>
            <span className="num">{formatPct(position.contribution_risque_pct, 2, false)}</span>
          </div>
        )
      })}
    </div>
  )
}

export default function Risk() {
  const [resource, setResource] = useState(initialState)

  const loadMetrics = useCallback(async () => {
    setResource((current) => ({ ...current, loading: true, error: '' }))
    try {
      const data = await riskApi.metrics(60)
      setResource({ data, loading: false, error: '' })
    } catch (error) {
      const status = error.response?.status
      const message = status === 503
        ? 'Données historiques insuffisantes'
        : status === 400
          ? extractError(error)
          : extractError(error)
      setResource((current) => ({ ...current, loading: false, error: message }))
    }
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(() => void loadMetrics(), 0)
    return () => window.clearTimeout(timer)
  }, [loadMetrics])

  const columns = useMemo(() => [
    { key: 'symbole', label: 'Actif', render: (position) => <Link to={`/markets/${encodeURIComponent(position.symbole)}`}>{position.symbole}</Link> },
    { key: 'valeur', label: 'Valeur', numeric: true, render: (position) => formatMoney(position.valeur) },
    { key: 'poids_pct', label: 'Poids', numeric: true, render: (position) => formatPct(position.poids_pct, 2, false) },
    { key: 'volatilite_annualisee', label: 'Volatilité annualisée', numeric: true, render: (position) => formatPct(position.volatilite_annualisee, 2, false) },
    { key: 'var_95_pct', label: 'VaR 95 %', numeric: true, render: (position) => formatPct(position.var_95_pct, 2, false) },
    { key: 'contribution_risque_pct', label: 'Contribution au risque', numeric: true, render: (position) => formatPct(position.contribution_risque_pct, 2, false) },
  ], [])

  return (
    <div className="risk-page">
      {resource.loading && <Card title="Métriques de risque"><Skeleton lines={7} /></Card>}
      {!resource.loading && resource.error && <ErrorState message={resource.error} onRetry={loadMetrics} />}
      {!resource.loading && !resource.error && resource.data && (
        <>
          <div className="risk-overview">
            <Card className="risk-level-card">
              <span className="risk-label">Niveau de risque</span>
              <strong className="risk-level-value">{riskLevel(resource.data.volatilite_annualisee)}</strong>
              <span className="risk-caption">Indicatif, calculé par l’interface</span>
              <span className="num risk-volatility">{formatPct(resource.data.volatilite_annualisee, 2, false)} annualisée</span>
            </Card>
            <StatCard label="VaR 95 %" value={formatMoney(resource.data.var_95_montant)} description={`${formatPct(resource.data.var_95_pct, 2, false)} sur les positions`} />
            <StatCard label="Sharpe" value={formatNumber(resource.data.sharpe_ratio, 3)} description="Rendement ajusté du risque" />
            <StatCard label="Drawdown maximal" value={formatPct(resource.data.drawdown_max_pct, 2, false)} description={`${formatNumber(resource.data.periode_jours, 0)} jours observés`} />
          </div>

          <div className="risk-summary-grid">
            <Card title="Exposition du portefeuille">
              <div className="risk-exposure">
                <div><span>Valeur totale</span><strong className="num">{formatMoney(resource.data.valeur_totale)}</strong></div>
                <div><span>Liquidités</span><strong className="num">{formatMoney(resource.data.solde)}</strong></div>
                <div><span>Valeur des positions</span><strong className="num">{formatMoney(resource.data.valeur_positions)}</strong></div>
                <div><span>Concentration HHI</span><strong className="num">{formatNumber(resource.data.concentration_hhi, 3)}</strong></div>
                <div><span>Positions ouvertes</span><strong className="num">{formatNumber(resource.data.nombre_positions, 0)}</strong></div>
              </div>
              {resource.data.avertissement && <p className="risk-warning">{resource.data.avertissement}</p>}
            </Card>
            <Card title="Contributions au risque">
              {resource.data.positions.length
                ? <RiskBars positions={resource.data.positions} />
                : <EmptyState title="Aucune position ouverte" description="Le portefeuille est actuellement exposé uniquement aux liquidités." />}
            </Card>
          </div>

          <Card title="Risque par position">
            {resource.data.positions.length
              ? <DataTable columns={columns} rows={resource.data.positions} rowKey="position_id" />
              : <EmptyState title="Aucune position à analyser" description="Les métriques de risque sont nulles pour un portefeuille sans position." />}
          </Card>
          <div className="risk-footnote">
            <Badge variant="info">Période : {formatNumber(resource.data.periode_jours, 0)} jours</Badge>
            <span>Les indicateurs sont pédagogiques et ne constituent pas une recommandation financière.</span>
          </div>
        </>
      )}
    </div>
  )
}
