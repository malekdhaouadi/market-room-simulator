import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import * as marketApi from '../api/market'
import { extractError } from '../api/errors'
import useAuth from '../context/useAuth'
import useMarketData from '../context/useMarketData'
import Card from '../components/ui/Card'
import DataTable from '../components/ui/DataTable'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import SpriteAnimation from '../animations/SpriteAnimation'
import MarketQuoteBadge from '../components/market/MarketQuoteBadge'
import {
  categoryForAsset,
  categoryLabels,
  categoryOrder,
  favoritesStorageKey,
  readFavorites,
} from './markets/market-categories'
import {
  FavoriteToggle,
  QuoteCell,
  VariationCell,
} from './markets/market-list-helpers'
import './markets.css'

export default function Markets() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const { getQuote, getVariation } = useMarketData()
  const [assets, setAssets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [quoteStates, setQuoteStates] = useState({})
  const [categoryFilter, setCategoryFilter] = useState('')
  const [search, setSearch] = useState('')
  const storageKey = favoritesStorageKey(user?.id)
  const [favoriteState, setFavoriteState] = useState(() => ({
    storageKey,
    symbols: readFavorites(storageKey),
  }))
  const favorites = favoriteState.storageKey === storageKey
    ? favoriteState.symbols
    : readFavorites(storageKey)

  const toggleFavorite = useCallback((symbole) => {
    if (!storageKey) return
    setFavoriteState((state) => {
      const current = state.storageKey === storageKey ? state.symbols : readFavorites(storageKey)
      const next = new Set(current)
      if (next.has(symbole)) next.delete(symbole)
      else next.add(symbole)
      try {
        localStorage.setItem(storageKey, JSON.stringify([...next]))
      } catch {
        return state
      }
      return { storageKey, symbols: next }
    })
  }, [storageKey])

  const loadQuote = useCallback(async (asset) => {
    setQuoteStates((current) => ({
      ...current,
      [asset.symbole]: { ...current[asset.symbole], loading: true, data: null, error: '', variation: null, variationError: '' },
    }))
    const [quoteResult, variationResult] = await Promise.allSettled([
      getQuote(asset.symbole),
      getVariation(asset.symbole),
    ])
    setQuoteStates((current) => ({
      ...current,
      [asset.symbole]: {
        loading: false,
        data: quoteResult.status === 'fulfilled' ? quoteResult.value : null,
        error: quoteResult.status === 'rejected'
          ? quoteResult.reason.response?.status === 503
            ? 'Cotation indisponible'
            : extractError(quoteResult.reason)
          : '',
        variation: variationResult.status === 'fulfilled' ? variationResult.value : null,
        variationError: variationResult.status === 'rejected'
          ? variationResult.reason.response?.status === 503
            ? 'Cotation indisponible'
            : extractError(variationResult.reason)
          : '',
      },
    }))
  }, [getQuote, getVariation])

  const loadAssets = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await marketApi.assets()
      setAssets(data)
      setQuoteStates(Object.fromEntries(data.map((asset) => [
        asset.symbole,
        { loading: true, data: null, error: '', variation: null, variationError: '' },
      ])))
      setLoading(false)
      void Promise.allSettled(data.map((asset) => loadQuote(asset)))
    } catch (requestError) {
      setError(extractError(requestError))
      setLoading(false)
    }
  }, [loadQuote])

  useEffect(() => {
    const timer = window.setTimeout(() => void loadAssets(), 0)
    return () => window.clearTimeout(timer)
  }, [loadAssets])

  const filteredAssets = useMemo(() => {
    const query = search.trim().toLocaleLowerCase('fr-FR')
    return assets.filter((asset) => {
      const matchesCategory = !categoryFilter || categoryForAsset(asset) === categoryFilter
      const matchesSearch = !query
        || asset.symbole.toLocaleLowerCase('fr-FR').includes(query)
        || asset.nom.toLocaleLowerCase('fr-FR').includes(query)
      return matchesCategory && matchesSearch
    })
  }, [assets, categoryFilter, search])

  const favoriteAssets = useMemo(
    () => filteredAssets.filter((asset) => favorites.has(asset.symbole)),
    [favorites, filteredAssets],
  )

  const regularAssets = useMemo(
    () => filteredAssets.filter((asset) => !favorites.has(asset.symbole)),
    [favorites, filteredAssets],
  )

  const groupedAssets = useMemo(() => {
    const availableCategories = [...new Set(regularAssets.map(categoryForAsset))]
    const orderedCategories = [
      ...categoryOrder.filter((category) => availableCategories.includes(category)),
      ...availableCategories.filter((category) => !categoryOrder.includes(category)).sort(),
    ]
    return orderedCategories.map((category) => ({
      category,
      label: categoryLabels[category] || category,
      assets: regularAssets.filter((asset) => categoryForAsset(asset) === category),
    }))
  }, [regularAssets])

  const columns = useMemo(() => [
    {
      key: 'favori',
      label: 'Favori',
      sortable: false,
      render: (asset) => (
        <FavoriteToggle
          active={favorites.has(asset.symbole)}
          symbole={asset.symbole}
          onToggle={() => toggleFavorite(asset.symbole)}
        />
      ),
    },
    {
      key: 'symbole',
      label: 'Symbole',
      render: (asset) => <Link to={`/markets/${encodeURIComponent(asset.symbole)}`}>{asset.symbole}</Link>,
    },
    { key: 'nom', label: 'Nom' },
    {
      key: 'prix',
      label: 'Dernier prix',
      numeric: true,
      sortable: false,
      render: (asset) => (
        <QuoteCell
          asset={asset}
          state={quoteStates[asset.symbole]}
          onRetry={() => loadQuote(asset)}
        />
      ),
    },
    {
      key: 'variation',
      label: 'Variation',
      numeric: true,
      sortable: false,
      render: (asset) => (
        <VariationCell
          asset={asset}
          state={quoteStates[asset.symbole]}
          onRetry={() => loadQuote(asset)}
        />
      ),
    },
    {
      key: 'source',
      label: 'Source',
      sortable: false,
      render: (asset) => {
        const quoteState = quoteStates[asset.symbole]
        if (quoteState?.loading) return <Skeleton className="market-source-skeleton" />
        return <MarketQuoteBadge source={quoteState?.data?.source} />
      },
    },
  ], [favorites, loadQuote, quoteStates, toggleFavorite])

  return (
    <div className="page-placeholder markets-page">
      <header className="markets-heading">
        <div className="markets-filters">
          <label className="market-search">
            <Search size={16} aria-hidden="true" />
            <span className="sr-only">Rechercher un actif</span>
            <input
              type="search"
              value={search}
              placeholder="Symbole ou nom"
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>
          <label>
            <span className="sr-only">Filtrer par type</span>
            <select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
              <option value="">Tous les types</option>
              {categoryOrder.map((category) => (
                <option key={category} value={category}>{categoryLabels[category]}</option>
              ))}
            </select>
          </label>
        </div>
      </header>

      {loading && (
        <Card title="Actifs disponibles">
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12, padding: '32px 0' }}>
            <SpriteAnimation sprite="chart-build" mode="loop" fps={8} size={140} alt="Chargement des marchés…" />
            <span style={{ fontSize: 12, color: 'var(--text-dim)' }}>Chargement des marchés…</span>
          </div>
        </Card>
      )}
      {!loading && error && <ErrorState message={error} onRetry={loadAssets} />}
      {!loading && !error && assets.length === 0 && (
        <EmptyState title="Aucun actif disponible" description="La liste des actifs est actuellement vide." />
      )}
      {!loading && !error && favorites.size === 0 && (
        <Card title="Favoris" className="markets-favorites-empty">
          <EmptyState
            title="Aucun favori"
            description="Cliquez sur l'étoile d'un actif pour l'ajouter à vos favoris"
          />
        </Card>
      )}
      {!loading && !error && favoriteAssets.length > 0 && (
        <Card title="Favoris">
          <DataTable
            columns={columns}
            rows={favoriteAssets}
            rowKey="symbole"
            onRowClick={(asset) => navigate(`/markets/${encodeURIComponent(asset.symbole)}`)}
          />
        </Card>
      )}
      {!loading && !error && assets.length > 0 && filteredAssets.length === 0 && (
        <EmptyState title="Aucun résultat" description="Modifiez le type ou le texte de recherche." />
      )}
      {!loading && !error && groupedAssets.map((group) => (
        <Card title={group.label} key={group.category}>
          <DataTable
            columns={columns}
            rows={group.assets}
            rowKey="symbole"
            emptyMessage="Aucun actif dans cette catégorie."
            onRowClick={(asset) => navigate(`/markets/${encodeURIComponent(asset.symbole)}`)}
          />
        </Card>
      ))}
    </div>
  )
}
