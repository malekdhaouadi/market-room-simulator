/**
 * useLearnData
 *
 * Fetches progress, leçons for the active parcours, and apports.
 * Public API: { progress, lecons, apports, parcours, loading, error,
 *               switchParcours, refetch }
 *
 * The linter rule react-hooks/set-state-in-effect requires that no setState
 * call be reachable synchronously from the effect body — not even through a
 * helper function. The only pattern that satisfies this rule is placing all
 * setState calls inside .then() / .catch() callbacks passed directly to the
 * Promise, never in an async function called from the effect.
 */
import { useEffect, useState } from 'react'
import { getProgress, getLecons, getApports } from '../../api/gamification'
import { extractError } from '../../api/errors'

// ---------------------------------------------------------------------------
// Pure loader — no hooks, no setState, no React imports.
// Returns { progress, apports, lecons, locked }.
// 403 on getLecons → lecons: null, locked: true (not an error).
// Any other error is re-thrown.
// ---------------------------------------------------------------------------
async function loadAll(parcours) {
  const [progress, apports] = await Promise.all([getProgress(), getApports()])

  let lecons = null
  let locked = false
  try {
    lecons = await getLecons(parcours)
  } catch (err) {
    if (err?.response?.status === 403) {
      locked = true
    } else {
      throw err
    }
  }

  return { progress, apports, lecons, locked }
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------
export default function useLearnData() {
  const [state, setState] = useState({ status: 'loading', data: null, error: null })
  const [parcours, setParcours] = useState('DEBUTANT')
  const [reloadKey, setReloadKey] = useState(0)

  // Single effect — body contains NO setState, NO calls to any function that
  // contains setState. All state updates live in .then() / .catch() callbacks.
  useEffect(() => {
    let cancelled = false

    loadAll(parcours).then(
      (data) => {
        if (!cancelled) setState({ status: 'ready', data, error: null })
      },
      (err) => {
        if (!cancelled) setState({ status: 'error', data: null, error: extractError(err) })
      },
    )

    return () => { cancelled = true }
  }, [parcours, reloadKey])

  // Event handlers — the only callers of setState({ status: 'loading' }).
  // Old data is preserved (data not reset to null) to avoid a flash of empty
  // content during a refetch.
  function switchParcours(next) {
    setState(s => ({ ...s, status: 'loading' }))
    setParcours(next)
  }

  function refetch() {
    setState(s => ({ ...s, status: 'loading' }))
    setReloadKey(k => k + 1)
  }

  // Derive the same names the original hook returned so callers need no changes.
  const loading  = state.status === 'loading'
  const error    = state.error
  const progress = state.data?.progress ?? null
  const apports  = state.data?.apports  ?? null
  // lecons: when locked the original hook returned { locked: true, parcours }.
  // Preserve that shape exactly.
  const lecons   = state.data?.locked
    ? { locked: true, parcours }
    : (state.data?.lecons ?? null)

  return {
    progress, lecons, apports, parcours,
    loading, error,
    switchParcours,
    refetch,
  }
}
