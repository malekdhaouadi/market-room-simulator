import { Line, LineChart, ResponsiveContainer, Tooltip } from 'recharts'
import Badge from '../../components/ui/Badge'
import EmptyState from '../../components/ui/EmptyState'
import { formatDate, formatDateTime, formatNumber, formatPct, formatPrice } from '../../utils/format'

const featureLabels = {
  ret_1: 'Rendement sur 1 jour',
  ret_5: 'Rendement sur 5 jours',
  ret_10: 'Rendement sur 10 jours',
  ma5_ratio: 'Écart à la moyenne mobile 5 jours',
  ma20_ratio: 'Écart à la moyenne mobile 20 jours',
  rsi_14: 'Indice de force relative (14 jours)',
  vol_20: 'Volatilité sur 20 jours',
  volume_ratio: 'Volume relatif',
}

function signedNumber(value) {
  const magnitude = formatNumber(Math.abs(value), 5)
  return value > 0 ? `+${magnitude}` : value < 0 ? `−${magnitude}` : magnitude
}

export function PredictionExplanation({ features }) {
  const sorted = [...features].sort((first, second) => Math.abs(second.contribution) - Math.abs(first.contribution))
  const maximum = Math.max(...sorted.map((feature) => Math.abs(feature.contribution)), 0)

  return (
    <>
      <div className="ai-shap-legend">
        <span className="is-negative">Pousse vers la baisse</span>
        <span className="is-positive">Pousse vers la hausse</span>
      </div>
      <div className="ai-features">
        {sorted.map((feature) => {
          const width = maximum ? Math.abs(feature.contribution) / maximum * 50 : 0
          return (
            <div className="ai-feature" key={feature.variable}>
              <div className="ai-feature-label">
                <span>{featureLabels[feature.variable] || 'Autre facteur'}</span>
                <span className="num">{signedNumber(feature.contribution)}</span>
              </div>
              <div className="ai-diverging-track" aria-hidden="true">
                <span className="ai-diverging-axis" />
                <span
                  className={`ai-diverging-bar ${feature.contribution < 0 ? 'toward-down' : 'toward-up'}`}
                  style={{ width: `${width}%` }}
                />
              </div>
            </div>
          )
        })}
      </div>
    </>
  )
}

export function CloseChart({ candles, symbole }) {
  const data = (candles || [])
    .filter((candle) => candle.cloture !== null
      && candle.cloture !== undefined
      && Number.isFinite(Number(candle.cloture)))
    .sort((first, second) => new Date(first.date) - new Date(second.date))
    .map((candle) => ({ date: formatDate(candle.date), close: Number(candle.cloture) }))

  if (data.length < 2) {
    return <EmptyState title="Historique indisponible" description="Aucune clôture suffisante pour tracer un mois." />
  }

  return (
    <div className="ai-mini-chart" role="img" aria-label={`${symbole}, cours de clôture sur un mois`}>
      <ResponsiveContainer width="100%" height={76}>
        <LineChart data={data} margin={{ top: 4, right: 2, bottom: 2, left: 2 }}>
          <Tooltip
            labelFormatter={(label) => label}
            formatter={(value) => formatPrice(symbole, Number(value))}
          />
          <Line
            type="monotone"
            dataKey="close"
            name="Clôture"
            stroke="var(--sceptre)"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function GlobalImportance({ features }) {
  const sorted = [...features].sort((first, second) => second.importance_pct - first.importance_pct)
  const maximum = Math.max(...sorted.map((feature) => feature.importance_pct), 0)

  return (
    <div className="ai-global-features">
      {sorted.map((feature) => (
        <div className="ai-global-feature" key={feature.variable}>
          <div className="ai-feature-label">
            <span>{featureLabels[feature.variable] || 'Autre facteur'}</span>
            <span className="num">{formatPct(feature.importance_pct, 2, false)}</span>
          </div>
          <div className="ai-global-track" aria-hidden="true">
            <span style={{ width: `${maximum ? feature.importance_pct / maximum * 100 : 0}%` }} />
          </div>
        </div>
      ))}
    </div>
  )
}

export function PredictionHistory({ items }) {
  return (
    <div className="ai-history-list">
      {items.map((item) => (
        <div className="ai-history-row" key={item.id}>
          <span className="num">{formatDateTime(item.date)}</span>
          <Badge variant={item.direction === 'HAUSSE' ? 'gain' : 'loss'}>{item.direction}</Badge>
          <span className="num">{formatPct(item.confiance * 100, 1, false)}</span>
        </div>
      ))}
    </div>
  )
}
