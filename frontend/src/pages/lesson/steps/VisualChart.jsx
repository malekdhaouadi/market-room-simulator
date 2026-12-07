function chartPath(values, min, max) {
  const width = 460
  const height = 150
  const inset = 18
  const range = max - min || 1
  return values.map((value, index) => {
    const x = inset + (index * (width - inset * 2)) / Math.max(values.length - 1, 1)
    const y = height - inset - ((value - min) / range) * (height - inset * 2)
    return `${index === 0 ? 'M' : 'L'} ${x} ${y}`
  }).join(' ')
}

function CandleChart({ data }) {
  const width = 460
  const height = 170
  const values = data.flatMap((candle) => [candle.high, candle.low])
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const y = (price) => height - 18 - ((price - min) / range) * (height - 36)
  const cellWidth = (width - 48) / Math.max(data.length, 1)

  return (
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Graphique en chandeliers">
      <title>Graphique en chandeliers</title>
      <line x1="20" y1={height - 18} x2={width - 20} y2={height - 18} className="lesson-chart-axis" />
      {data.map((candle, index) => {
        const x = 24 + cellWidth * index + cellWidth / 2
        const rising = candle.close >= candle.open
        const top = y(Math.max(candle.open, candle.close))
        const bodyHeight = Math.max(3, Math.abs(y(candle.close) - y(candle.open)))
        return (
          <g key={`${candle.open}-${index}`} className={rising ? 'lesson-candle-up' : 'lesson-candle-down'}>
            <line x1={x} y1={y(candle.high)} x2={x} y2={y(candle.low)} className="lesson-candle-wick" />
            <rect
              x={x - Math.min(20, cellWidth * 0.26)}
              y={top}
              width={Math.min(40, cellWidth * 0.52)}
              height={bodyHeight}
              rx="2"
              className="lesson-candle-body"
            />
            <title>{`Ouverture ${candle.open}, plus haut ${candle.high}, plus bas ${candle.low}, clôture ${candle.close}`}</title>
          </g>
        )
      })}
    </svg>
  )
}

function LineChart({ data }) {
  const series = Object.entries(data).filter(([, values]) => Array.isArray(values))
  const allValues = series.flatMap(([, values]) => values)
  if (allValues.length === 0) return null
  const min = Math.min(...allValues)
  const max = Math.max(...allValues)
  const classes = {
    cours: 'lesson-line-price',
    mm20: 'lesson-line-average',
    mm50: 'lesson-line-slow',
    bande_haute: 'lesson-line-band',
    bande_basse: 'lesson-line-band',
  }

  return (
    <svg viewBox="0 0 460 150" role="img" aria-label="Graphique de cours et indicateurs">
      <title>Graphique de cours et indicateurs</title>
      <line x1="18" y1="132" x2="442" y2="132" className="lesson-chart-axis" />
      {series.map(([name, values]) => (
        <path key={name} d={chartPath(values, min, max)} className={classes[name] || 'lesson-line-average'} />
      ))}
    </svg>
  )
}

function BarChart({ data }) {
  const max = Math.max(0.01, ...data.map((item) => Math.abs(item.valeur)))
  const zeroX = 290
  const halfWidth = 210
  const rowHeight = 32

  return (
    <svg
      viewBox={`0 0 460 ${Math.max(78, data.length * rowHeight + 20)}`}
      role="img"
      aria-label="Graphique à barres de contributions"
    >
      <title>Contributions au modèle</title>
      <line x1={zeroX} y1="8" x2={zeroX} y2={data.length * rowHeight + 8} className="lesson-chart-axis" />
      {data.map((item, index) => {
        const barWidth = (Math.abs(item.valeur) / max) * halfWidth
        const x = item.valeur < 0 ? zeroX - barWidth : zeroX
        const y = 16 + index * rowHeight
        return (
          <g key={`${item.nom}-${index}`} className={item.valeur < 0 ? 'lesson-bar-negative' : 'lesson-bar-positive'}>
            <text x="8" y={y + 15} className="lesson-chart-label">{item.nom}</text>
            <rect x={x} y={y} width={barWidth} height="18" rx="3" className="lesson-chart-bar" />
            <text x={item.valeur < 0 ? x - 5 : x + barWidth + 5} y={y + 14} className="lesson-chart-value">
              {item.valeur}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

export default function VisualChart({ visuel }) {
  if (!visuel) return null
  if (visuel.kind === 'chandeliers') return <CandleChart data={visuel.data} />
  if (visuel.kind === 'courbe') return <LineChart data={visuel.data} />
  if (visuel.kind === 'barres') return <BarChart data={visuel.data} />
  return null
}
