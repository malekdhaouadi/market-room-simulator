import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import * as aiApi from '../api/ai'
import * as marketApi from '../api/market'
import { extractError } from '../api/errors'
import Badge from '../components/ui/Badge'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Pnl from '../components/ui/Pnl'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import useMarketData from '../context/useMarketData'
import SpriteAnimation from '../animations/SpriteAnimation'
import AiBrainLoader from './learn/AiBrainLoader'
import { formatNumber, formatPct, formatPrice } from '../utils/format'
import { favoritesStorageKey, readFavorites } from './markets/market-categories'
import { CloseChart, GlobalImportance, PredictionExplanation, PredictionHistory } from './ai/AIVisualizations'
import './ai.css'

const AI_TIPS = [
  'Le Gradient Boosting enchaîne de petits arbres de décision, chacun corrigeant les erreurs du précédent.',
  'SHAP mesure la contribution de chaque variable à la prédiction finale.',
  'L’exactitude est mesurée en validation glissante, sur des jours que le modèle n’a jamais vus.',
  'La confiance proche de 50 % signale une indécision du modèle.',
  'Les données de marché sont bruitées : le modèle apprend des tendances statistiques.',
]

function marketError(error) {
  return error.response?.status === 503 ? 'Cotation indisponible' : extractError(error)
}

export default function AI() {
  const { user } = useAuth()
  const { getQuote, getVariation, getHistory } = useMarketData()
  const storageKey = favoritesStorageKey(user?.id)
  const favorites = useMemo(() => readFavorites(storageKey), [storageKey])
  const brainRef = useRef(null)
  const [assets, setAssets] = useState([])
  const [selectedSymbol, setSelectedSymbol] = useState('')
  const [assetsState, setAssetsState] = useState({ loading: true, error: '' })
  const [marketState, setMarketState] = useState({
    quote: null,
    variation: null,
    candles: [],
    loading: false,
    historyLoading: false,
    quoteError: '',
    historyError: '',
  })
  const [predictionState, setPredictionState] = useState({ data: null, loading: false, error: '' })
  const [importanceState, setImportanceState] = useState({ data: null, loading: false, error: '' })
  const [historyState, setHistoryState] = useState({ data: null, loading: false, error: '' })
  const [retraining, setRetraining] = useState(false)

  const loadAssets = useCallback(async () => {
    setAssetsState({ loading: true, error: '' })
    try {
      const data = await marketApi.assets()
      setAssets(data)
      setSelectedSymbol((current) => current || data[0]?.symbole || '')
      setAssetsState({ loading: false, error: '' })
    } catch (error) {
      setAssetsState({ loading: false, error: extractError(error) })
    }
  }, [])

  const loadMarketData = useCallback(async (symbole) => {
    if (!symbole) return
    setMarketState((current) => ({
      ...current,
      loading: true,
      historyLoading: true,
      quoteError: '',
      historyError: '',
    }))
    const [quoteResult, variationResult, historyResult] = await Promise.allSettled([
      getQuote(symbole),
      getVariation(symbole),
      getHistory(symbole, '1mo'),
    ])
    setMarketState({
      quote: quoteResult.status === 'fulfilled' ? quoteResult.value : null,
      variation: variationResult.status === 'fulfilled' ? variationResult.value : null,
      candles: historyResult.status === 'fulfilled' ? historyResult.value.candles || [] : [],
      loading: false,
      historyLoading: false,
      quoteError: quoteResult.status === 'rejected' ? marketError(quoteResult.reason) : '',
      historyError: historyResult.status === 'rejected'
        ? marketError(historyResult.reason)
        : variationResult.status === 'rejected'
          ? marketError(variationResult.reason)
          : '',
    })
  }, [getHistory, getQuote, getVariation])

  const loadPrediction = useCallback(async (symbole, retrain = false) => {
    if (!symbole) return
    setPredictionState((current) => ({ ...current, loading: true, error: '' }))
    setRetraining(retrain)
    try {
      const data = await aiApi.predict(symbole, retrain)
      setPredictionState({ data, loading: false, error: '' })
    } catch (error) {
      setPredictionState((current) => ({ ...current, loading: false, error: extractError(error) }))
    } finally {
      setRetraining(false)
    }
  }, [])

  const loadImportance = useCallback(async (symbole) => {
    if (!symbole) return
    setImportanceState((current) => ({ ...current, loading: true, error: '' }))
    try {
      const data = await aiApi.globalImportance(symbole)
      setImportanceState({ data, loading: false, error: '' })
    } catch (error) {
      setImportanceState((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  const loadHistory = useCallback(async (symbole) => {
    if (!symbole) return
    setHistoryState((current) => ({ ...current, loading: true, error: '' }))
    try {
      const data = await aiApi.history(symbole)
      setHistoryState({ data, loading: false, error: '' })
    } catch (error) {
      setHistoryState((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(() => void loadAssets(), 0)
    return () => window.clearTimeout(timer)
  }, [loadAssets])

  useEffect(() => {
    if (!selectedSymbol) return undefined
    const timer = window.setTimeout(() => {
      void Promise.allSettled([
        loadMarketData(selectedSymbol),
        loadPrediction(selectedSymbol),
        loadImportance(selectedSymbol),
        loadHistory(selectedSymbol),
      ])
    }, 0)
    return () => window.clearTimeout(timer)
  }, [loadHistory, loadImportance, loadMarketData, loadPrediction, selectedSymbol])

  const importanceFeatures = useMemo(() => importanceState.data?.features || [], [importanceState.data])
  const orderedAssets = useMemo(
    () => [...assets].sort((first, second) => Number(favorites.has(second.symbole)) - Number(favorites.has(first.symbole))),
    [assets, favorites],
  )
  const favoriteAssets = orderedAssets.filter((asset) => favorites.has(asset.symbole))
  const otherAssets = orderedAssets.filter((asset) => !favorites.has(asset.symbole))

  return (
    <div className="ai-page">
      <div className="ai-toolbar">
        <label className="ai-asset-picker">
          <span>Actif à analyser</span>
          {assetsState.loading
            ? <Skeleton />
            : assetsState.error
              ? <span className="ai-inline-error">{assetsState.error}</span>
              : (
                <select value={selectedSymbol} onChange={(event) => setSelectedSymbol(event.target.value)}>
                  {favoriteAssets.length > 0 && (
                    <optgroup label="Favoris">
                      {favoriteAssets.map((asset) => <option key={asset.symbole} value={asset.symbole}>{asset.symbole} — {asset.nom}</option>)}
                    </optgroup>
                  )}
                  <optgroup label={favoriteAssets.length > 0 ? 'Autres actifs' : 'Actifs disponibles'}>
                    {otherAssets.map((asset) => <option key={asset.symbole} value={asset.symbole}>{asset.symbole} — {asset.nom}</option>)}
                  </optgroup>
                </select>
              )}
        </label>
        <button
          className="btn btn-primary"
          type="button"
          disabled={!selectedSymbol || retraining || predictionState.loading}
          onClick={() => void loadPrediction(selectedSymbol, true)}
        >
          {retraining
            ? (
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <SpriteAnimation ref={brainRef} sprite="ai-brain" mode="loop" fps={9} endFrame={6} size={20} alt="" />
                Réentraînement…
              </span>
            )
            : 'Réentraîner'}
        </button>
        <span className="ai-cache-note">Cache du modèle : 6 h</span>
      </div>
      {assetsState.error && <ErrorState message={assetsState.error} onRetry={loadAssets} />}
      {!assetsState.loading && !assetsState.error && assets.length === 0 && (
        <EmptyState title="Aucun actif disponible" description="La prédiction nécessite un actif de marché." />
      )}
      {selectedSymbol && (
        <>
          <div className="ai-result-grid">
            <Card title="Prix de marché" className="ai-market-block">
              {marketState.loading && <Skeleton lines={3} />}
              {marketState.quoteError && <ErrorState message={marketState.quoteError} onRetry={() => void loadMarketData(selectedSymbol)} />}
              {!marketState.loading && !marketState.quoteError && marketState.quote && (
                <>
                  <span className="ai-symbol">{selectedSymbol}</span>
                  <strong className="ai-market-price num">{formatPrice(selectedSymbol, marketState.quote.prix)}</strong>
                  <Badge variant="warn">
                    {marketState.quote.source === 'stale'
                      ? 'Dernière valeur connue'
                      : ['live', 'cache'].includes(marketState.quote.source)
                        ? 'Différé'
                        : marketState.quote.source || '—'}
                  </Badge>
                  <div className="ai-day-variation">
                    <span>Variation du jour</span>
                    {marketState.variation === null
                      ? <span className="ai-no-variation">—</span>
                      : <Pnl value={marketState.variation * 100} percent />}
                  </div>
                  {marketState.historyLoading
                    ? <Skeleton className="ai-chart-skeleton" />
                    : marketState.historyError
                      ? <ErrorState message={marketState.historyError} onRetry={() => void loadMarketData(selectedSymbol)} />
                      : <CloseChart candles={marketState.candles} symbole={selectedSymbol} />}
                </>
              )}
              {!marketState.loading && !marketState.quoteError && !marketState.quote && (
                <EmptyState title="Cotation indisponible" description="Aucun prix n’a été reçu pour cet actif." />
              )}
            </Card>

            <Card title="Prédiction du modèle (demain)" className="ai-prediction-block">
              {predictionState.loading && <AiBrainLoader tips={AI_TIPS} />}
              {predictionState.error && <ErrorState message={predictionState.error} onRetry={() => void loadPrediction(selectedSymbol)} />}
              {!predictionState.loading && !predictionState.error && predictionState.data && (
                <>
                  <div className="ai-prediction-heading">
                    <strong className={`ai-direction ${predictionState.data.direction === 'HAUSSE' ? 'is-up' : 'is-down'}`}>
                      {predictionState.data.direction}
                    </strong>
                    <Badge variant="info">{predictionState.data.modele}</Badge>
                  </div>
                  <div className="ai-confidence">
                    <div><span>Confiance</span><strong className="num">{formatPct(predictionState.data.confiance * 100, 1, false)}</strong></div>
                    <div className="ai-confidence-track" role="progressbar" aria-label="Niveau de confiance" aria-valuenow={Math.round(predictionState.data.confiance * 100)} aria-valuemin="0" aria-valuemax="100">
                      <span style={{ width: `${Math.min(100, Math.max(0, predictionState.data.confiance * 100))}%` }} />
                    </div>
                  </div>
                  <h3>Facteurs explicatifs (SHAP)</h3>
                  {predictionState.data.explications.length
                    ? <PredictionExplanation features={predictionState.data.explications} />
                    : <EmptyState title="Aucune explication disponible" />}
                  <div className="ai-model-note">
                    <span>Exactitude en validation glissante (5 périodes jamais vues)</span>
                    <strong className="num">{predictionState.data.accuracy_validation == null ? '—' : formatPct(predictionState.data.accuracy_validation * 100, 1, false)}</strong>
                  </div>
                  <div className="ai-model-note">
                    <span>Référence naïve (toujours la tendance majoritaire)</span>
                    <strong className="num">{predictionState.data.accuracy_naif == null ? '—' : formatPct(predictionState.data.accuracy_naif * 100, 1, false)}</strong>
                  </div>
                  <p className="ai-confidence-note">
                    Une confiance proche de 50 % indique que le modèle n&apos;a pas de conviction forte. Le modèle n&apos;est utile que si son exactitude en validation dépasse la référence naïve.
                  </p>
                  {predictionState.data.avertissement && <p className="ai-warning">{predictionState.data.avertissement}</p>}
                </>
              )}
            </Card>
          </div>

          <div className="ai-insights-grid">
            <Card title="Importance globale des variables">
              {importanceState.loading && <Skeleton lines={6} />}
              {importanceState.error && <ErrorState message={importanceState.error} onRetry={() => void loadImportance(selectedSymbol)} />}
              {importanceState.data && !importanceState.loading && (
                <>
                  <p className="ai-insight-description">
                    Importance moyenne des valeurs SHAP calculée sur <span className="num">{formatNumber(importanceState.data.n_samples, 0)}</span> observations.
                  </p>
                  {importanceFeatures.length
                    ? <GlobalImportance features={importanceFeatures} />
                    : <EmptyState title="Aucune importance disponible" />}
                </>
              )}
            </Card>
            <Card title="Historique des prédictions">
              {historyState.loading && <Skeleton lines={5} />}
              {historyState.error && <ErrorState message={historyState.error} onRetry={() => void loadHistory(selectedSymbol)} />}
              {historyState.data && !historyState.loading && (
                historyState.data.length
                  ? <PredictionHistory items={historyState.data} />
                  : <EmptyState title="Aucune prédiction enregistrée" description="L’historique apparaîtra après une première analyse." />
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  )
}
