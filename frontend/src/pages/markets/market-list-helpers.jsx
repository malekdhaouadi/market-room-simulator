import { RotateCw, Star } from 'lucide-react'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import { formatPrice } from '../../utils/format'

function RetryQuote({ asset, onRetry, label }) {
  return (
    <span className="market-quote-error">
      Indisponible
      <button
        className="icon-button"
        type="button"
        aria-label={`Réessayer ${label} ${asset.symbole}`}
        onClick={onRetry}
      >
        <RotateCw size={18} aria-hidden="true" />
      </button>
    </span>
  )
}

export function QuoteCell({ asset, state, onRetry }) {
  if (!state || state.loading) return <Skeleton className="market-quote-skeleton" />
  if (state.error) return <RetryQuote asset={asset} onRetry={onRetry} label="la cotation" />
  return <span className="num">{formatPrice(asset.symbole, state.data.prix)}</span>
}

export function VariationCell({ asset, state, onRetry }) {
  if (!state || state.loading) return <Skeleton className="market-variation-skeleton" />
  if (state.variationError) return <RetryQuote asset={asset} onRetry={onRetry} label="la variation" />
  if (state.variation === null) return <span className="market-variation-unavailable">—</span>
  return <Pnl value={state.variation * 100} percent />
}

export function FavoriteToggle({ active, onToggle, symbole }) {
  return (
    <button
      className={`market-favorite${active ? ' is-active' : ''}`}
      type="button"
      aria-label={active ? `Retirer ${symbole} des favoris` : `Ajouter ${symbole} aux favoris`}
      aria-pressed={active}
      onClick={onToggle}
    >
      <Star size={18} fill={active ? 'currentColor' : 'none'} aria-hidden="true" />
    </button>
  )
}

