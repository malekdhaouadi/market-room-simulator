import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Skeleton from '../../components/ui/Skeleton'
import { formatNumber } from '../../utils/format'

const axisTick = {
  fill: 'var(--text-dim)',
  fontFamily: 'var(--font-mono)',
  fontSize: 11,
}

export default function AssetAllocationChart({ resource, onRetry }) {
  if (resource.loading) {
    return <Card title="Répartition des actifs"><Skeleton lines={8} /></Card>
  }

  if (resource.error) {
    return <Card title="Répartition des actifs"><ErrorState message={resource.error} onRetry={onRetry} /></Card>
  }

  const portfolio = resource.data
  const total = Number(portfolio?.valeur_totale)
  const allocations = [
    { symbole: 'Liquidités', valeur: Number(portfolio?.solde) },
    ...(portfolio?.positions || [])
      .filter((position) => position.ouverte)
      .map((position) => ({ symbole: position.symbole, valeur: Number(position.valeur) })),
  ].filter((item) => Number.isFinite(item.valeur))

  if (!allocations.length || !Number.isFinite(total) || total <= 0) {
    return (
      <Card title="Répartition des actifs">
        <EmptyState title="Aucune donnée de répartition" description="La répartition apparaîtra lorsque votre portefeuille sera valorisé." />
      </Card>
    )
  }

  const data = allocations
    .map((allocation) => ({
      symbole: allocation.symbole,
      poids: (allocation.valeur / total) * 100,
    }))
    .sort((first, second) => second.poids - first.poids)

  return (
    <Card title="Répartition des actifs">
      <div
        className="dashboard-chart"
        role="img"
        aria-label="Répartition en pourcentage des liquidités et positions ouvertes"
      >
        <ResponsiveContainer width="100%" height={Math.max(230, data.length * 30)}>
          <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, bottom: 4, left: 4 }}>
            <CartesianGrid stroke="var(--chart-grid)" horizontal={false} />
            <XAxis
              type="number"
              domain={[0, 'dataMax']}
              axisLine={{ stroke: 'var(--border)' }}
              tickLine={{ stroke: 'var(--border)' }}
              tick={axisTick}
              tickFormatter={(value) => `${formatNumber(value, 1)} %`}
            />
            <YAxis
              type="category"
              dataKey="symbole"
              width={76}
              axisLine={false}
              tickLine={false}
              tick={axisTick}
            />
            <Tooltip
              formatter={(value) => [`${formatNumber(Number(value), 2)} %`, 'Poids']}
              contentStyle={{
                backgroundColor: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius-ctl)',
              }}
              labelStyle={{ color: 'var(--java)' }}
              itemStyle={{ color: 'var(--java)' }}
              cursor={{ fill: 'var(--surface-alt)' }}
            />
            <Bar dataKey="poids" fill="var(--sceptre)" maxBarSize={24} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}
