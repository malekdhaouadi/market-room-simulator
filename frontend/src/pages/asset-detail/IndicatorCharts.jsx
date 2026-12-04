import {
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import { formatDate, formatNumber } from '../../utils/format'

const axisStyle = { fill: 'var(--text-dim)', fontFamily: 'var(--font-mono)', fontSize: 11 }

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="chart-tooltip">
      <strong>{label}</strong>
      {payload.map((item) => (
        <div key={item.dataKey}>
          <span>{item.name}</span>
          <span className="num">{formatNumber(item.value, 2)}</span>
        </div>
      ))}
    </div>
  )
}

function toSeries(points) {
  return (points || [])
    .filter((point) => point.valeur !== null && point.valeur !== undefined && Number.isFinite(Number(point.valeur)))
    .map((point) => ({ date: formatDate(point.date), value: Number(point.valeur) }))
}

function RsiChart({ points }) {
  const data = toSeries(points)
  return (
    <Card title="RSI 14">
      {!data.length ? <EmptyState description="Aucune valeur RSI disponible pour cette période." /> : (
        <div className="indicator-chart">
          <ResponsiveContainer width="100%" height={210}>
            <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
              <CartesianGrid stroke="var(--chart-grid)" />
              <XAxis dataKey="date" tick={axisStyle} tickLine={false} axisLine={{ stroke: 'var(--border)' }} interval="preserveStartEnd" />
              <YAxis domain={[0, 100]} tick={axisStyle} tickLine={false} axisLine={false} />
              <Tooltip content={<ChartTooltip />} />
              <ReferenceLine y={30} stroke="var(--soil)" strokeDasharray="3 3" />
              <ReferenceLine y={70} stroke="var(--soil)" strokeDasharray="3 3" />
              <Line
                type="monotone"
                dataKey="value"
                name="RSI"
                stroke="var(--sceptre)"
                strokeWidth={2}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

function MacdChart({ macd, signal }) {
  const signalByDate = new Map(toSeries(signal).map((point) => [point.date, point.value]))
  const data = toSeries(macd)
    .filter((point) => signalByDate.has(point.date))
    .map((point) => ({
      date: point.date,
      macd: point.value,
      signal: signalByDate.get(point.date),
      histogram: point.value - signalByDate.get(point.date),
    }))

  return (
    <Card title="MACD">
      {!data.length ? <EmptyState description="Aucune valeur MACD disponible pour cette période." /> : (
        <div className="indicator-chart">
          <ResponsiveContainer width="100%" height={210}>
            <ComposedChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
              <CartesianGrid stroke="var(--chart-grid)" />
              <XAxis dataKey="date" tick={axisStyle} tickLine={false} axisLine={{ stroke: 'var(--border)' }} interval="preserveStartEnd" />
              <YAxis tick={axisStyle} tickLine={false} axisLine={false} tickFormatter={(value) => formatNumber(value, 2)} />
              <Tooltip content={<ChartTooltip />} />
              <ReferenceLine y={0} stroke="var(--border-strong)" />
              <Bar dataKey="histogram" name="MACD − signal" isAnimationActive={false}>
                {data.map((point) => (
                  <Cell
                    key={point.date}
                    fill={point.histogram >= 0 ? 'var(--sceptre)' : 'var(--danger)'}
                  />
                ))}
              </Bar>
              <Line
                type="monotone"
                dataKey="macd"
                name="MACD"
                stroke="var(--soil)"
                strokeWidth={1}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="signal"
                name="Signal"
                stroke="var(--cerulean)"
                strokeWidth={1}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

export default function IndicatorCharts({ data }) {
  return (
    <>
      <RsiChart points={data.rsi14} />
      <MacdChart macd={data.macd} signal={data.macd_signal} />
    </>
  )
}
