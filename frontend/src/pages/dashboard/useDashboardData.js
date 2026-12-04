import { useCallback, useEffect, useState } from 'react'
import { extractError } from '../../api/errors'
import { list as listOrders } from '../../api/orders'
import { get as getPortfolio, history as getPortfolioHistory } from '../../api/portfolio'
import { metrics as getRiskMetrics } from '../../api/risk'

const initialResource = { data: null, loading: true, error: null }

async function loadResource(setResource, request, mapError = extractError) {
  setResource((current) => ({ ...current, loading: true, error: null }))
  try {
    const data = await request()
    setResource({ data, loading: false, error: null })
  } catch (error) {
    setResource((current) => ({
      ...current,
      loading: false,
      error: mapError(error),
    }))
  }
}

export default function useDashboardData(period) {
  const [portfolio, setPortfolio] = useState(initialResource)
  const [history, setHistory] = useState(initialResource)
  const [risk, setRisk] = useState(initialResource)
  const [orders, setOrders] = useState(initialResource)

  const loadPortfolio = useCallback(
    () => loadResource(setPortfolio, getPortfolio),
    [],
  )
  const loadHistory = useCallback(
    () => loadResource(setHistory, () => getPortfolioHistory(period)),
    [period],
  )
  const loadRisk = useCallback(
    () => loadResource(
      setRisk,
      () => getRiskMetrics(60),
      (error) => error.response?.status === 503
        ? 'Données historiques insuffisantes'
        : extractError(error),
    ),
    [],
  )
  const loadOrders = useCallback(
    () => loadResource(setOrders, listOrders),
    [],
  )

  useEffect(() => {
    Promise.allSettled([loadPortfolio(), loadRisk(), loadOrders()])
  }, [loadPortfolio, loadRisk, loadOrders])

  useEffect(() => {
    Promise.allSettled([loadHistory()])
  }, [loadHistory])

  const reloadAll = useCallback(
    () => Promise.allSettled([
      loadPortfolio(),
      loadHistory(),
      loadRisk(),
      loadOrders(),
    ]),
    [loadHistory, loadPortfolio, loadRisk, loadOrders],
  )

  return {
    portfolio,
    history,
    risk,
    orders,
    loadPortfolio,
    loadHistory,
    loadRisk,
    loadOrders,
    reloadAll,
  }
}
