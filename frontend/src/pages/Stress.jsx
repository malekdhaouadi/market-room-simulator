import { useCallback, useEffect, useMemo, useState } from 'react'
import * as stressApi from '../api/stress'
import { extractError } from '../api/errors'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import LevelBanner from '../components/ui/LevelBanner'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import { formatMoney, formatNumber, formatPct } from '../utils/format'
import './stress.css'

function IndicatorBars({ result }) {
  const indicators = [
    { key: 'ratio', label: 'Solvabilité', before: result.ratio_avant, after: result.ratio_apres, suffix: '%', scale: 20, worse: (a, b) => b < a },
    { key: 'npl', label: 'Taux de créances douteuses', before: result.npl_avant, after: result.npl_apres, suffix: '%', scale: 10, worse: (a, b) => b > a },
    { key: 'profit', label: 'Rentabilité', before: result.rentabilite_avant, after: result.rentabilite_apres, suffix: '%', scale: 20, worse: (a, b) => b < a },
    { key: 'liquidity', label: 'Liquidité', before: result.liquidite_avant, after: result.liquidite_apres, suffix: 'x', scale: 2, worse: (a, b) => b < a },
  ]

  return (
    <div className="stress-indicators">
      {indicators.filter((item) => item.before !== null && item.before !== undefined).map((item) => {
        const degraded = item.worse(item.before, item.after)
        const beforeWidth = Math.min(100, Math.abs(item.before) / item.scale * 100)
        const afterWidth = Math.min(100, Math.abs(item.after) / item.scale * 100)
        return (
          <div className="stress-indicator" key={item.key}>
            <div className="stress-indicator-heading">
              <strong>{item.label}</strong>
              <span className={`num${degraded ? ' is-degraded' : ''}`}>
                {formatNumber(item.before, 2)} → {formatNumber(item.after, 2)} {item.suffix}
              </span>
            </div>
            <div className="stress-bars">
              <span className="stress-bar-label">Avant</span>
              <div className="stress-bar-track" aria-hidden="true"><span style={{ width: `${beforeWidth}%` }} /></div>
              <span className="stress-bar-label">Après</span>
              <div className="stress-bar-track" aria-hidden="true">
                <span className={degraded ? 'is-degraded' : ''} style={{ width: `${afterWidth}%` }} />
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}

function BankResult({ title, result }) {
  return (
    <Card title={title} className="stress-bank-result">
      <IndicatorBars result={result} />
      <div className="stress-loss">
        <span>Pertes estimées</span>
        <strong className="num">{formatMoney(result.pertes_estimees)}</strong>
      </div>
      {result.avertissement && <p className="stress-disclaimer">{result.avertissement}</p>}
    </Card>
  )
}

export default function Stress() {
  const { user } = useAuth()
  const [banks, setBanks] = useState([])
  const [scenarios, setScenarios] = useState([])
  const [banksState, setBanksState] = useState({ loading: true, error: '' })
  const [scenariosState, setScenariosState] = useState({ loading: true, error: '' })
  const [scenarioId, setScenarioId] = useState('')
  const [bankAId, setBankAId] = useState('')
  const [bankBId, setBankBId] = useState('')
  const [comparison, setComparison] = useState(null)
  const [running, setRunning] = useState(false)
  const [runError, setRunError] = useState('')

  const loadBanks = useCallback(async () => {
    setBanksState({ loading: true, error: '' })
    try {
      const data = await stressApi.banks()
      setBanks(data)
      setBankAId((current) => current || String(data[0]?.id || ''))
      setBankBId((current) => current || String(data[1]?.id || ''))
      setBanksState({ loading: false, error: '' })
    } catch (error) {
      setBanksState({ loading: false, error: extractError(error) })
    }
  }, [])

  const loadScenarios = useCallback(async () => {
    setScenariosState({ loading: true, error: '' })
    try {
      const data = await stressApi.scenarios()
      setScenarios(data)
      setScenarioId((current) => current || String(data[0]?.id || ''))
      setScenariosState({ loading: false, error: '' })
    } catch (error) {
      setScenariosState({ loading: false, error: extractError(error) })
    }
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void Promise.allSettled([loadBanks(), loadScenarios()])
    }, 0)
    return () => window.clearTimeout(timer)
  }, [loadBanks, loadScenarios])

  const selectedScenario = useMemo(
    () => scenarios.find((scenario) => String(scenario.id) === scenarioId),
    [scenarioId, scenarios],
  )

  async function runComparison() {
    if (!scenarioId || !bankAId || !bankBId || bankAId === bankBId) return
    setRunning(true)
    setRunError('')
    setComparison(null)
    try {
      const result = await stressApi.compare(Number(scenarioId), Number(bankAId), Number(bankBId))
      setComparison(result)
    } catch (error) {
      setRunError(extractError(error))
    } finally {
      setRunning(false)
    }
  }

  const optionsLoading = banksState.loading || scenariosState.loading
  const cannotCompare = optionsLoading || !scenarioId || !bankAId || !bankBId || bankAId === bankBId || running

  return (
    <div className="stress-page">
      <LevelBanner minNiveau="INTERMEDIAIRE" userNiveau={user?.niveau ?? 'DEBUTANT'} />
      <Card title="Scénario de stress" className="stress-scenario-card">
        {optionsLoading && <Skeleton lines={4} />}
        {banksState.error && <ErrorState message={banksState.error} onRetry={loadBanks} />}
        {scenariosState.error && <ErrorState message={scenariosState.error} onRetry={loadScenarios} />}
        {!optionsLoading && !banksState.error && banks.length === 0 && (
          <EmptyState title="Aucune banque disponible" description="Aucune banque n’est configurée pour les simulations." />
        )}
        {!optionsLoading && !scenariosState.error && scenarios.length === 0 && (
          <EmptyState title="Aucun scénario disponible" description="Aucun scénario de stress n’est configuré." />
        )}
        {!optionsLoading && banks.length > 0 && scenarios.length > 0 && (
          <>
            <div className="stress-select-grid">
              <label>
                <span>Scénario</span>
                <select value={scenarioId} onChange={(event) => setScenarioId(event.target.value)}>
                  {scenarios.map((scenario) => <option key={scenario.id} value={scenario.id}>{scenario.nom}</option>)}
                </select>
              </label>
              <label>
                <span>Banque A</span>
                <select value={bankAId} onChange={(event) => setBankAId(event.target.value)}>
                  {banks.map((bank) => <option key={bank.id} value={bank.id}>{bank.nom}</option>)}
                </select>
              </label>
              <label>
                <span>Banque B</span>
                <select value={bankBId} onChange={(event) => setBankBId(event.target.value)}>
                  {banks.map((bank) => <option key={bank.id} value={bank.id}>{bank.nom}</option>)}
                </select>
              </label>
              <button className="btn btn-primary" type="button" disabled={cannotCompare} onClick={() => void runComparison()}>
                {running ? 'Simulation…' : 'Comparer les banques'}
              </button>
            </div>
            {bankAId === bankBId && <p className="stress-validation">Sélectionnez deux banques différentes.</p>}
            {selectedScenario && (
              <div className="stress-scenario-detail">
                <p>{selectedScenario.description || selectedScenario.nom}</p>
                <div>
                  <span>PIB <b className="num">{formatPct(selectedScenario.variation_pib, 2, true)}</b></span>
                  <span>Chômage <b className="num">{formatNumber(selectedScenario.variation_chomage, 2)} pp</b></span>
                  <span>Taux longs <b className="num">{formatNumber(selectedScenario.variation_taux, 2)} pp</b></span>
                  <span>Actions <b className="num">{formatPct(selectedScenario.variation_marche, 2, true)}</b></span>
                </div>
              </div>
            )}
          </>
        )}
      </Card>

      {runError && <ErrorState message={runError} onRetry={() => void runComparison()} />}
      {running && <Card title="Calcul en cours"><Skeleton lines={6} /></Card>}
      {comparison && (
        <>
          <div className="stress-results-grid">
            <BankResult title={comparison.banque_a.banque.nom} result={comparison.banque_a} />
            <BankResult title={comparison.banque_b.banque.nom} result={comparison.banque_b} />
          </div>
          <Card title="Conclusion de la comparaison">
            <p>{comparison.conclusion}</p>
            <span className="stress-threshold-note" title="Repères pédagogiques : solvabilité 8 %, créances douteuses 5 %, rentabilité 0 %, liquidité 1,0x. Ils ne constituent pas des seuils réglementaires et varient selon le cadre d’analyse.">
              Seuils indicatifs
            </span>
          </Card>
        </>
      )}
      {!comparison && !running && !runError && (
        <EmptyState title="Aucune simulation lancée" description="Choisissez un scénario et deux banques pour comparer leur résistance." />
      )}
    </div>
  )
}
