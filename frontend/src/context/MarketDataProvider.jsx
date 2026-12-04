import { useCallback, useMemo, useRef, useState } from 'react'
import * as marketApi from '../api/market'
import { extractError } from '../api/errors'
import { formatTimeParis } from '../utils/format'
import MarketDataContext from './market-data-context'

const CACHE_TTL = 60_000
const CACHE_PREFIX = 'kairo.market.'
const LAST_UPDATE_KEY = `${CACHE_PREFIX}last-update`

function storageGet(key) {
  try {
    return window.sessionStorage.getItem(key)
  } catch {
    return null
  }
}

function storageSet(key, value) {
  try {
    window.sessionStorage.setItem(key, value)
  } catch {
    return
  }
}

function storageRemove(key) {
  try {
    window.sessionStorage.removeItem(key)
  } catch {
    return
  }
}

function readLastUpdate() {
  const value = storageGet(LAST_UPDATE_KEY)
  return value ? formatTimeParis(value) : ''
}

function getErrorMessage(error, resource) {
  if (resource === 'quote' && error.response?.status === 503) return 'Cotation indisponible'
  return extractError(error)
}

export function MarketDataProvider({ children }) {
  const cacheRef = useRef(new Map())
  const pendingRef = useRef(new Map())
  const queueRef = useRef({ active: 0, items: [] })
  const lastUpdateAtRef = useRef(Date.parse(storageGet(LAST_UPDATE_KEY) || '') || 0)
  const [lastUpdate, setLastUpdate] = useState(readLastUpdate)
  const [quoteErrors, setQuoteErrors] = useState({})
  const [historyErrors, setHistoryErrors] = useState({})

  const runQueue = useCallback(function processQueue() {
    const queue = queueRef.current
    while (queue.active < 4 && queue.items.length) {
      const task = queue.items.shift()
      queue.active += 1
      Promise.resolve()
        .then(task.work)
        .then(task.resolve, task.reject)
        .finally(() => {
          queue.active -= 1
          processQueue()
        })
    }
  }, [])

  const enqueue = useCallback((work) => new Promise((resolve, reject) => {
    queueRef.current.items.push({ work, resolve, reject })
    runQueue()
  }), [runQueue])

  const readCache = useCallback((key) => {
    const memoryEntry = cacheRef.current.get(key)
    if (memoryEntry && Date.now() - memoryEntry.cachedAt < CACHE_TTL) return memoryEntry

    const stored = storageGet(`${CACHE_PREFIX}${key}`)
    if (!stored) return null
    try {
      const entry = JSON.parse(stored)
      if (Date.now() - entry.cachedAt < CACHE_TTL) {
        cacheRef.current.set(key, entry)
        return entry
      }
      storageRemove(`${CACHE_PREFIX}${key}`)
    } catch {
      storageRemove(`${CACHE_PREFIX}${key}`)
    }
    return null
  }, [])

  const writeCache = useCallback((key, data) => {
    const entry = { cachedAt: Date.now(), receivedAt: new Date().toISOString(), data }
    cacheRef.current.set(key, entry)
    storageSet(`${CACHE_PREFIX}${key}`, JSON.stringify(entry))
    return entry
  }, [])

  const getResource = useCallback((key, work, onSuccess, onError) => {
    const cached = readCache(key)
    if (cached) {
      onSuccess(cached.data, cached.receivedAt)
      return Promise.resolve(cached.data)
    }

    const pending = pendingRef.current.get(key)
    if (pending) return pending

    const request = enqueue(work)
      .then((data) => {
        const entry = writeCache(key, data)
        onSuccess(data, entry.receivedAt)
        return data
      })
      .catch((error) => {
        onError(error)
        throw error
      })
      .finally(() => pendingRef.current.delete(key))
    pendingRef.current.set(key, request)
    return request
  }, [enqueue, readCache, writeCache])

  const getQuote = useCallback((symbole) => {
    setQuoteErrors((current) => ({ ...current, [symbole]: '' }))
    return getResource(
      `quote.${symbole}`,
      () => marketApi.quote(symbole),
      (_data, receivedAt) => {
        const time = receivedAt || new Date().toISOString()
        const timestamp = Date.parse(time)
        if (Number.isFinite(timestamp) && timestamp >= lastUpdateAtRef.current) {
          lastUpdateAtRef.current = timestamp
          setLastUpdate(formatTimeParis(time))
          storageSet(LAST_UPDATE_KEY, time)
        }
        setQuoteErrors((current) => ({ ...current, [symbole]: '' }))
      },
      (error) => setQuoteErrors((current) => ({
        ...current,
        [symbole]: getErrorMessage(error, 'quote'),
      })),
    )
  }, [getResource])

  const getHistory = useCallback((symbole, period = '1mo') => {
    setHistoryErrors((current) => ({ ...current, [symbole]: '' }))
    return getResource(
      `history.${symbole}.${period}`,
      () => marketApi.history(symbole, period),
      () => setHistoryErrors((current) => ({ ...current, [symbole]: '' })),
      (error) => setHistoryErrors((current) => ({
        ...current,
        [symbole]: getErrorMessage(error, 'history'),
      })),
    )
  }, [getResource])

  const getVariation = useCallback(async (symbole) => {
    const [quoteData, historyData] = await Promise.all([
      getQuote(symbole),
      getHistory(symbole, '1mo'),
    ])
    const closes = (historyData.candles || [])
      .filter((candle) => candle.cloture !== null
        && candle.cloture !== undefined
        && Number.isFinite(Number(candle.cloture)))
      .sort((first, second) => new Date(first.date) - new Date(second.date))
    if (closes.length < 2) return null
    const previousClose = Number(closes[closes.length - 2].cloture)
    return previousClose > 0 ? (quoteData.prix - previousClose) / previousClose : null
  }, [getHistory, getQuote])

  const value = useMemo(() => ({
    getQuote,
    getHistory,
    getVariation,
    lastUpdate,
    quoteErrors,
    historyErrors,
  }), [getHistory, getQuote, getVariation, historyErrors, lastUpdate, quoteErrors])

  return <MarketDataContext.Provider value={value}>{children}</MarketDataContext.Provider>
}
