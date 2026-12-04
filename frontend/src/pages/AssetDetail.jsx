import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import * as marketApi from '../api/market'
import * as portfolioApi from '../api/portfolio'
import useMarketData from '../context/useMarketData'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Segmented from '../components/ui/Segmented'
import Skeleton from '../components/ui/Skeleton'
import CandleChart from '../components/charts/CandleChart'
import { extractError } from '../api/errors'
import AssetPosition from './asset-detail/AssetPosition'
import AssetQuoteHeader from './asset-detail/AssetQuoteHeader'
import IndicatorCharts from './asset-detail/IndicatorCharts'
import OrderPanel from './asset-detail/OrderPanel'
import './asset-detail.css'
import './asset-trading.css'

const initialResource = { loading: true, data: null, error: '' }
const periods = [
  { value: '1d', label: <span className="num">1J</span> },
  { value: '5d', label: <span className="num">5J</span> },
  { value: '1mo', label: <span className="num">1M</span> },
  { value: '3mo', label: <span className="num">3M</span> },
  { value: '6mo', label: <span className="num">6M</span> },
  { value: '1y', label: <span className="num">1A</span> },
  { value: '2y', label: <span className="num">2A</span> },
  { value: '5y', label: <span className="num">5A</span> },
]

export default function AssetDetail() {
  const { symbole = '' } = useParams()
  const { getQuote, getHistory, getVariation } = useMarketData()
  const [period, setPeriod] = useState('1mo')
  const [overlayOptions, setOverlayOptions] = useState({ ma20: true, ma50: true, bollinger: false })
  const [assetResource, setAssetResource] = useState(initialResource)
  const [quoteResource, setQuoteResource] = useState(initialResource)
  const [variationResource, setVariationResource] = useState(initialResource)
  const [historyResource, setHistoryResource] = useState(initialResource)
  const [indicatorsResource, setIndicatorsResource] = useState(initialResource)
  const [portfolioResource, setPortfolioResource] = useState(initialResource)
  const [positionsResource, setPositionsResource] = useState(initialResource)

  const requestAsset = useCallback(() => marketApi.assets()
    .then((data) => setAssetResource({ loading: false, data, error: '' }))
    .catch((error) => setAssetResource({ loading: false, data: null, error: extractError(error) })), [])

  const loadAsset = useCallback(() => {
    setAssetResource({ loading: true, data: null, error: '' })
    return requestAsset()
  }, [requestAsset])

  const requestQuote = useCallback(async () => {
    const [quoteResult, variationResult] = await Promise.allSettled([
      getQuote(symbole),
      getVariation(symbole),
    ])
    setQuoteResource(quoteResult.status === 'fulfilled'
      ? { loading: false, data: quoteResult.value, error: '' }
      : {
        loading: false,
        data: null,
        error: quoteResult.reason.response?.status === 503
          ? 'Cotation indisponible'
          : extractError(quoteResult.reason),
      })
    setVariationResource(variationResult.status === 'fulfilled'
      ? { loading: false, data: variationResult.value, error: '' }
      : {
        loading: false,
        data: null,
        error: variationResult.reason.response?.status === 503
          ? 'Cotation indisponible'
          : extractError(variationResult.reason),
      })
  }, [getQuote, getVariation, symbole])

  const loadQuote = useCallback(() => {
    setQuoteResource({ loading: true, data: null, error: '' })
    setVariationResource({ loading: true, data: null, error: '' })
    return requestQuote()
  }, [requestQuote])

  const requestHistory = useCallback(() => getHistory(symbole, period)
    .then((data) => setHistoryResource({ loading: false, data, error: '' }))
    .catch((error) => setHistoryResource({
      loading: false,
      data: null,
      error: error.response?.status === 503 ? 'Cotation indisponible' : extractError(error),
    })), [getHistory, period, symbole])

  const loadHistory = useCallback(() => {
    setHistoryResource({ loading: true, data: null, error: '' })
    return requestHistory()
  }, [requestHistory])

  const requestIndicators = useCallback(() => marketApi.indicators(symbole, period)
    .then((data) => setIndicatorsResource({ loading: false, data, error: '' }))
    .catch((error) => setIndicatorsResource({ loading: false, data: null, error: extractError(error) })), [period, symbole])

  const loadIndicators = useCallback(() => {
    setIndicatorsResource({ loading: true, data: null, error: '' })
    return requestIndicators()
  }, [requestIndicators])

  const requestPortfolio = useCallback(() => portfolioApi.get()
    .then((data) => setPortfolioResource({ loading: false, data, error: '' }))
    .catch((error) => setPortfolioResource({ loading: false, data: null, error: extractError(error) })), [])

  const loadPortfolio = useCallback(() => {
    setPortfolioResource({ loading: true, data: null, error: '' })
    return requestPortfolio()
  }, [requestPortfolio])

  const requestPositions = useCallback(() => portfolioApi.positions()
    .then((data) => setPositionsResource({ loading: false, data, error: '' }))
    .catch((error) => setPositionsResource({ loading: false, data: null, error: extractError(error) })), [])

  const loadPositions = useCallback(() => {
    setPositionsResource({ loading: true, data: null, error: '' })
    return requestPositions()
  }, [requestPositions])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void Promise.allSettled([requestAsset(), requestQuote(), requestPortfolio(), requestPositions()])
    }, 0)
    return () => window.clearTimeout(timer)
  }, [requestAsset, requestPortfolio, requestPositions, requestQuote])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void Promise.allSettled([requestHistory(), requestIndicators()])
    }, 0)
    return () => window.clearTimeout(timer)
  }, [requestHistory, requestIndicators])

  const asset = assetResource.data?.find((item) => item.symbole === symbole)
  const position = positionsResource.data?.find((item) => item.symbole === symbole && item.ouverte)
  const overlays = useMemo(() => ({
    ma20: overlayOptions.ma20 ? indicatorsResource.data?.ma20 || [] : [],
    ma50: overlayOptions.ma50 ? indicatorsResource.data?.ma50 || [] : [],
    bollinger: overlayOptions.bollinger ? indicatorsResource.data?.bollinger || [] : [],
  }), [indicatorsResource.data, overlayOptions])
  const unknownAsset = assetResource.data && !asset

  if (unknownAsset) {
    return (
      <div className="page-placeholder asset-detail-page">
        <EmptyState
          title="Actif introuvable"
          description="Cet actif ne figure pas dans la liste des marchés disponibles."
          action={<Link className="btn btn-ghost" to="/markets">Explorer les marchés</Link>}
        />
      </div>
    )
  }

  return (
    <div className="page-placeholder asset-detail-page">
      <AssetQuoteHeader
        asset={asset}
        symbole={symbole}
        assetResource={{ ...assetResource, onRetry: loadAsset }}
        quoteResource={quoteResource}
        variationResource={variationResource}
        candles={historyResource.data?.candles}
        historyLoading={historyResource.loading}
        onRetryQuote={loadQuote}
      />

      <div className="asset-detail-layout">
        <section className="asset-main">
          <Card title="Cours historique" actions={(
            <Segmented
              options={periods}
              value={period}
              label="Période de l’historique"
              onChange={(value) => {
                if (value === period) return
                setHistoryResource({ loading: true, data: null, error: '' })
                setIndicatorsResource({ loading: true, data: null, error: '' })
                setPeriod(value)
              }}
            />
          )}>
            {historyResource.loading && (
              <div className="asset-chart-placeholder"><Skeleton lines={9} /></div>
            )}
            {historyResource.error && <ErrorState message={historyResource.error} onRetry={loadHistory} />}
            {historyResource.data && !historyResource.data.candles.length && (
              <EmptyState description="Aucune bougie n’est disponible pour cette période." />
            )}
            {historyResource.data?.candles.length > 0 && (
              <CandleChart candles={historyResource.data.candles} overlays={overlays} />
            )}
            <div className="overlay-controls">
              {indicatorsResource.loading && <Skeleton className="overlay-skeleton" />}
              {indicatorsResource.data && (
                <>
                  <label>
                    <input
                      type="checkbox"
                      checked={overlayOptions.ma20}
                      onChange={(event) => setOverlayOptions((current) => ({ ...current, ma20: event.target.checked }))}
                    />
                    MM20
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={overlayOptions.ma50}
                      onChange={(event) => setOverlayOptions((current) => ({ ...current, ma50: event.target.checked }))}
                    />
                    MM50
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={overlayOptions.bollinger}
                      onChange={(event) => setOverlayOptions((current) => ({ ...current, bollinger: event.target.checked }))}
                    />
                    Bandes de Bollinger
                  </label>
                </>
              )}
            </div>
          </Card>

          <div className="asset-indicators">
            {indicatorsResource.loading && (
              <Card title="Indicateurs techniques"><div className="indicator-skeleton"><Skeleton lines={5} /></div></Card>
            )}
            {indicatorsResource.error && (
              <Card title="Indicateurs techniques">
                <ErrorState message={indicatorsResource.error} onRetry={loadIndicators} />
              </Card>
            )}
            {indicatorsResource.data && <IndicatorCharts data={indicatorsResource.data} />}
          </div>
        </section>

        <aside className="asset-sidebar">
          <OrderPanel
            symbole={symbole}
            quote={quoteResource.data}
            portfolioResource={portfolioResource}
            onRefreshPortfolio={loadPortfolio}
            onOrderSuccess={() => Promise.allSettled([loadPortfolio(), loadPositions()])}
          />
          <AssetPosition
            symbole={symbole}
            position={position}
            loading={positionsResource.loading}
            error={positionsResource.error}
            onRetry={loadPositions}
          />
        </aside>
      </div>
    </div>
  )
}
