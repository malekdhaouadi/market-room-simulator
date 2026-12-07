import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import SpriteAnimation from '../../animations/SpriteAnimation'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Segmented from '../../components/ui/Segmented'
import Skeleton from '../../components/ui/Skeleton'
import { formatDate, formatMoney, formatNumber } from '../../utils/format'

const periods = [
  { value: '5d', label: <span className="num">1S</span> },
  { value: '1mo', label: <span className="num">1M</span> },
  { value: '3mo', label: <span className="num">3M</span> },
  { value: '6mo', label: <span className="num">6M</span> },
  { value: '1y', label: <span className="num">1A</span> },
  { value: 'max', label: 'Tout' },
]

const axisTick = {
  fill: 'var(--text-dim)',
  fontFamily: 'var(--font-mono)',
  fontSize: 11,
}

export default function PortfolioHistoryChart({
  resource,
  period,
  onPeriodChange,
  capitalInitial,
  onRetry,
}) {
  const points = resource.data?.points || []
  return (
    <Card
      title="Évolution du portefeuille"
      actions={(
        <Segmented
          options={periods}
          value={period}
          onChange={onPeriodChange}
          label="Période de l’historique"
        />
      )}
    >
      {resource.loading && (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12, padding: '24px 0' }}>
          <SpriteAnimation sprite="chart-build" mode="loop" fps={8} size={160} alt="Chargement…" />
          <span style={{ fontSize: 12, color: 'var(--text-dim)' }}>Chargement de l&apos;historique…</span>
        </div>
      )}
      {resource.error && <ErrorState message={resource.error} onRetry={onRetry} />}
      {!resource.loading && !resource.error && points.length < 2 && (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, padding: '16px 0' }}>
          <SpriteAnimation sprite="chart-build" mode="hold" frame={7} size={120} alt="" />
          <EmptyState
            title="L'historique apparaîtra après votre premier ordre"
            description="La courbe se construira à partir des données quotidiennes du portefeuille."
          />
        </div>
      )}
      {!resource.loading && !resource.error && points.length >= 2 && (
        <div className="dashboard-history-chart">
          <ResponsiveContainer width="100%" height={310}>
            <AreaChart data={points} margin={{ top: 16, right: 18, bottom: 4, left: 8 }}>
              <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
              <XAxis
                dataKey="date"
                tick={axisTick}
                tickLine={false}
                axisLine={{ stroke: 'var(--border)' }}
                tickFormatter={formatDate}
                minTickGap={32}
              />
              <YAxis
                tick={axisTick}
                tickLine={false}
                axisLine={false}
                width={80}
                tickFormatter={(value) => formatNumber(value, 0)}
                domain={['auto', 'auto']}
              />
              <Tooltip
                labelFormatter={formatDate}
                formatter={(value) => [formatMoney(Number(value), 'EUR'), 'Valeur totale']}
                contentStyle={{
                  backgroundColor: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius-ctl)',
                }}
                labelStyle={{ color: 'var(--java)' }}
                itemStyle={{ color: 'var(--java)', fontFamily: 'var(--font-mono)' }}
              />
              {capitalInitial !== undefined && capitalInitial !== null && (
                <ReferenceLine
                  y={Number(capitalInitial)}
                  stroke="var(--cerulean)"
                  strokeDasharray="4 4"
                  label={{ value: 'Capital initial', fill: 'var(--text-dim)', position: 'insideTopRight' }}
                />
              )}
              <Area
                type="monotone"
                dataKey="valeur_totale"
                stroke="var(--sceptre)"
                strokeWidth={2}
                fill="var(--chart-area)"
                activeDot={{ r: 4 }}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}
