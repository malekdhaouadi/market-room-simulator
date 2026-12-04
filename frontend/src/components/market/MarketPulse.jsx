import { useEffect, useState } from 'react'
import { ArrowDownRight, ArrowUpRight } from 'lucide-react'
import Badge from '../ui/Badge'
import Skeleton from '../ui/Skeleton'
import useMarketData from '../../context/useMarketData'
import { formatPct, formatPrice } from '../../utils/format'
import './market-pulse.css'

const indices = [
  { symbole: '^FCHI', nom: 'CAC 40' },
  { symbole: '^STOXX50E', nom: 'Euro Stoxx 50' },
  { symbole: '^GDAXI', nom: 'DAX 40' },
  { symbole: '^FTSE', nom: 'FTSE 100' },
]

function Sparkline({ candles, label, positive }) {
  const closes = (candles || [])
    .filter((candle) => candle.cloture !== null
      && candle.cloture !== undefined
      && Number.isFinite(Number(candle.cloture)))
    .map((candle) => Number(candle.cloture))
  if (closes.length < 2) return <span className="pulse-spark-empty" aria-hidden="true" />
  const minimum = Math.min(...closes)
  const range = Math.max(...closes) - minimum || 1
  const points = closes.map((close, index) => {
    const x = (index / (closes.length - 1)) * 100
    const y = 28 - ((close - minimum) / range) * 24
    return `${x},${y}`
  }).join(' ')
  return (
    <svg
      className={`pulse-spark${positive ? ' is-positive' : ' is-negative'}`}
      viewBox="0 0 100 32"
      preserveAspectRatio="none"
      role="img"
      aria-label={`Évolution du ${label} sur un mois`}
    >
      <polyline points={points} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" />
    </svg>
  )
}

function IndexPulse({ index, compact }) {
  const { getQuote, getVariation, getHistory, quoteErrors } = useMarketData()
  const [state, setState] = useState({ loading: true, quote: null, variation: null, candles: [] })

  useEffect(() => {
    let active = true
    async function load() {
      const [quoteResult, variationResult, historyResult] = await Promise.allSettled([
        getQuote(index.symbole),
        getVariation(index.symbole),
        getHistory(index.symbole, '1mo'),
      ])
      if (!active) return
      setState({
        loading: false,
        quote: quoteResult.status === 'fulfilled' ? quoteResult.value : null,
        variation: variationResult.status === 'fulfilled' ? variationResult.value : null,
        candles: historyResult.status === 'fulfilled' ? historyResult.value.candles : [],
      })
    }
    void load()
    return () => { active = false }
  }, [getHistory, getQuote, getVariation, index.symbole])

  const value = state.quote ? formatPrice(index.symbole, state.quote.prix) : '—'
  const positive = state.variation !== null && state.variation >= 0
  const Arrow = positive ? ArrowUpRight : ArrowDownRight
  const variation = state.variation === null ? '—' : formatPct(state.variation * 100)
  const error = quoteErrors[index.symbole]

  if (compact) {
    return (
      <div className="pulse-compact-item" title={error || undefined}>
        <span className="pulse-name">{index.nom}</span>
        {state.loading
          ? <Skeleton className="pulse-compact-skeleton" />
          : <span className="pulse-level num">{value}</span>}
        <span className={`pulse-change num${state.variation === null ? '' : positive ? ' is-positive' : ' is-negative'}`}>
          {state.variation !== null && <Arrow size={18} aria-hidden="true" />}
          {state.loading ? <Skeleton className="pulse-compact-skeleton" /> : variation}
        </span>
      </div>
    )
  }

  return (
    <div className="pulse-index" title={error || undefined}>
      <span className="pulse-name">{index.nom}</span>
      {state.loading ? (
        <Skeleton className="pulse-value-skeleton" />
      ) : (
        <strong className="pulse-level num">{value}</strong>
      )}
      <div className="pulse-index-footer">
        <span className={`pulse-change num${state.variation === null ? '' : positive ? ' is-positive' : ' is-negative'}`}>
          {state.variation !== null && <Arrow size={18} aria-hidden="true" />}
          {state.loading ? <Skeleton className="pulse-compact-skeleton" /> : variation}
        </span>
        <Sparkline candles={state.candles} label={index.nom} positive={positive} />
      </div>
    </div>
  )
}

export default function MarketPulse({ compact = false }) {
  if (compact) {
    return (
      <section className="market-pulse market-pulse-compact" aria-label="Pulse du marché">
        {indices.map((index) => <IndexPulse compact key={index.symbole} index={index} />)}
      </section>
    )
  }

  return (
    <section className="market-pulse" aria-labelledby="market-pulse-title">
      <header className="pulse-header">
        <h2 id="market-pulse-title">KAIRO / PULSE DU MARCHÉ</h2>
        <Badge variant="warn">DONNÉES DIFFÉRÉES</Badge>
      </header>
      <div className="pulse-indices">
        {indices.map((index) => <IndexPulse key={index.symbole} index={index} />)}
      </div>
    </section>
  )
}
