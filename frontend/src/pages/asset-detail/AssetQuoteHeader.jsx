import { Link } from 'react-router-dom'
import { ArrowUpRight, Sparkles } from 'lucide-react'
import MarketQuoteBadge from '../../components/market/MarketQuoteBadge'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import { formatNumber, formatPrice } from '../../utils/format'

function CandleSummary({ symbole, candle, loading }) {
  const values = [
    { label: 'Ouverture', value: candle?.ouverture },
    { label: 'Haut', value: candle?.haut },
    { label: 'Bas', value: candle?.bas },
    { label: 'Clôture', value: candle?.cloture },
    { label: 'Volume', value: candle?.volume, volume: true },
  ]

  return (
    <dl className="asset-ohlc" aria-label="Données de la dernière bougie">
      {values.map((item) => (
        <div key={item.label}>
          <dt>{item.label}</dt>
          <dd className="num">
            {loading
              ? <Skeleton className="ohlc-skeleton" />
              : item.value === null || item.value === undefined
                ? '—'
                : item.volume
                  ? formatNumber(item.value, 0)
                  : formatPrice(symbole, item.value)}
          </dd>
        </div>
      ))}
    </dl>
  )
}

function RetryQuote({ onRetry }) {
  return (
    <span className="asset-quote-error">
      Indisponible
      <button className="btn btn-ghost" type="button" onClick={onRetry}>Réessayer</button>
    </span>
  )
}

export default function AssetQuoteHeader({
  asset,
  symbole,
  assetResource,
  quoteResource,
  variationResource,
  candles,
  historyLoading,
  onRetryQuote,
}) {
  const latestCandle = [...(candles || [])]
    .sort((first, second) => new Date(first.date) - new Date(second.date))
    .slice(-1)[0]

  return (
    <header className="asset-heading">
      <div className="asset-title">
        <div className="asset-name">
          <span className="asset-display-name">{asset?.nom || symbole}</span>
          <span className="asset-symbol">{symbole}</span>
        </div>
        {assetResource.loading && <Skeleton className="asset-name-skeleton" />}
        {assetResource.error && (
          <span className="asset-quote-error">
            {assetResource.error}
            <button className="btn btn-ghost" type="button" onClick={assetResource.onRetry}>Réessayer</button>
          </span>
        )}
        <Link className="btn btn-ghost asset-prediction-link" to={`/ai?symbole=${encodeURIComponent(symbole)}`}>
          <Sparkles size={18} aria-hidden="true" />
          Voir la prédiction IA
          <ArrowUpRight size={18} aria-hidden="true" />
        </Link>
      </div>
      <div className="asset-market-summary">
        <div className="asset-quote">
          {quoteResource.loading && <Skeleton className="asset-price-skeleton" />}
          {quoteResource.error && <RetryQuote onRetry={onRetryQuote} />}
          {quoteResource.data && (
            <>
              <strong className="asset-price num">{formatPrice(symbole, quoteResource.data.prix)}</strong>
              <MarketQuoteBadge source={quoteResource.data.source} />
            </>
          )}
          {variationResource.loading && <Skeleton className="asset-variation-skeleton" />}
          {!variationResource.loading && variationResource.error && (
            <RetryQuote onRetry={onRetryQuote} />
          )}
          {!variationResource.loading && !variationResource.error && variationResource.data !== null && (
            <Pnl value={variationResource.data * 100} percent />
          )}
          {!variationResource.loading && !variationResource.error && variationResource.data === null && '—'}
        </div>
        <CandleSummary symbole={symbole} candle={latestCandle} loading={historyLoading} />
      </div>
    </header>
  )
}
