import { useCallback, useEffect, useState } from 'react'
import { extractError } from '../../api/errors'
import { get as getPortfolio, positions as getPositions } from '../../api/portfolio'

const initialResource = { data: null, loading: true, error: null }

async function loadResource(setResource, request) {
  setResource((current) => ({ ...current, loading: true, error: null }))
  try {
    const data = await request()
    setResource({ data, loading: false, error: null })
  } catch (error) {
    setResource((current) => ({
      ...current,
      loading: false,
      error: extractError(error),
    }))
  }
}

export default function usePortfolioPageData(includeClosed) {
  const [portfolio, setPortfolio] = useState(initialResource)
  const [positions, setPositions] = useState(initialResource)

  const loadPortfolio = useCallback(
    () => loadResource(setPortfolio, getPortfolio),
    [],
  )
  const loadPositions = useCallback(
    () => loadResource(setPositions, () => getPositions(includeClosed)),
    [includeClosed],
  )

  useEffect(() => {
    Promise.allSettled([loadPortfolio()])
  }, [loadPortfolio])

  useEffect(() => {
    Promise.allSettled([loadPositions()])
  }, [loadPositions])

  const reloadAll = useCallback(
    () => Promise.allSettled([loadPortfolio(), loadPositions()]),
    [loadPortfolio, loadPositions],
  )

  return { portfolio, positions, loadPortfolio, loadPositions, reloadAll }
}
