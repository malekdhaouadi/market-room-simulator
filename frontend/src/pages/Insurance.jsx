import { useCallback, useEffect, useMemo, useState } from 'react'
import * as assuranceApi from '../api/assurance'
import { extractError } from '../api/errors'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import LevelBanner from '../components/ui/LevelBanner'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import { formatMoney, formatNumber, formatPct } from '../utils/format'
import './insurance.css'

const initialProfile = {
  age: '',
  sexe: '',
  profession_risque: false,
  situation_familiale: '',
  revenu_annuel: '',
  type_assurance: '',
  duree_mois: 12,
  franchise: 0,
}

const shapLabels = {
  age: 'Âge',
  sexe_m: 'Sexe masculin',
  profession_risque: 'Profession à risque',
  marie: 'Situation matrimoniale',
  revenu_annuel: 'Revenu annuel',
  type_auto: 'Assurance auto',
  type_habitation: 'Assurance habitation',
  type_vie: 'Assurance vie',
  type_sante: 'Assurance santé',
  duree_mois: 'Durée du contrat',
  franchise: 'Franchise',
}

function ShapBars({ features }) {
  const sorted = [...features].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
  const maximum = Math.max(...sorted.map((feature) => Math.abs(feature.contribution)), 0)
  return (
    <div className="insurance-shap">
      {sorted.map((feature) => (
        <div className="insurance-shap-row" key={feature.variable}>
          <div className="insurance-shap-label">
            <span>{shapLabels[feature.variable] || feature.variable}</span>
            <span className="num">{formatNumber(feature.valeur, 2)}</span>
          </div>
          <div className="insurance-shap-track" aria-hidden="true">
            <span
              className={feature.contribution >= 0 ? 'toward-up' : 'toward-down'}
              style={{ width: `${maximum ? Math.abs(feature.contribution) / maximum * 100 : 0}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}

export default function Insurance() {
  const { user } = useAuth()
  const [profile, setProfile] = useState(initialProfile)
  const [calculation, setCalculation] = useState({ data: null, loading: false, error: '' })
  const [provision, setProvision] = useState({ data: null, loading: true, error: '' })
  const [lastPayload, setLastPayload] = useState(null)

  const loadProvision = useCallback(async () => {
    setProvision((current) => ({ ...current, loading: true, error: '' }))
    try {
      const data = await assuranceApi.provisionnement()
      setProvision({ data, loading: false, error: '' })
    } catch (error) {
      setProvision((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  useEffect(() => {
    void loadProvision()
  }, [loadProvision])

  const rankedFeatures = useMemo(() => calculation.data?.explications || [], [calculation.data])

  const handleChange = (event) => {
    const { name, value, type, checked } = event.target
    setProfile((current) => ({ ...current, [name]: type === 'checkbox' ? checked : value }))
  }

  const runSimulation = useCallback(async (payload) => {
    setCalculation({ data: null, loading: true, error: '' })
    try {
      const data = await assuranceApi.simuler(payload)
      setCalculation({ data, loading: false, error: '' })
      setLastPayload(payload)
    } catch (error) {
      setCalculation((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  function submitSimulation(event) {
    event.preventDefault()
    const payload = {
      ...profile,
      age: Number(profile.age),
      revenu_annuel: Number(profile.revenu_annuel),
      duree_mois: Number(profile.duree_mois),
      franchise: Number(profile.franchise),
    }
    void runSimulation(payload)
  }

  return (
    <div className="insurance-page">
      <LevelBanner minNiveau="INTERMEDIAIRE" userNiveau={user?.niveau ?? 'DEBUTANT'} />
      <div className="insurance-main-grid">
        <Card title="Profil de simulation" className="insurance-profile-card">
          <form className="insurance-form" onSubmit={submitSimulation}>
            <label>Âge
              <input name="age" type="number" min="18" max="100" required value={profile.age} onChange={handleChange} />
            </label>
            <label>Sexe
              <select name="sexe" required value={profile.sexe} onChange={handleChange}>
                <option value="" disabled>Choisir</option>
                <option value="M">Homme</option>
                <option value="F">Femme</option>
              </select>
            </label>
            <label>Situation familiale
              <select name="situation_familiale" required value={profile.situation_familiale} onChange={handleChange}>
                <option value="" disabled>Choisir</option>
                <option value="CELIBATAIRE">Célibataire</option>
                <option value="MARIE">Marié(e)</option>
                <option value="DIVORCE">Divorcé(e)</option>
                <option value="VEUF">Veuf / veuve</option>
              </select>
            </label>
            <label>Revenu annuel (€)
              <input name="revenu_annuel" type="number" min="0" step="100" required value={profile.revenu_annuel} onChange={handleChange} />
            </label>
            <label>Type d’assurance
              <select name="type_assurance" required value={profile.type_assurance} onChange={handleChange}>
                <option value="" disabled>Choisir</option>
                <option value="AUTO">Auto</option>
                <option value="HABITATION">Habitation</option>
                <option value="VIE">Vie</option>
                <option value="SANTE">Santé</option>
              </select>
            </label>
            <label>Durée (mois)
              <input name="duree_mois" type="number" min="1" max="120" required value={profile.duree_mois} onChange={handleChange} />
            </label>
            <label>Franchise (€)
              <input name="franchise" type="number" min="0" max="10000" step="50" required value={profile.franchise} onChange={handleChange} />
            </label>
            <label className="insurance-risk-toggle">
              <input name="profession_risque" type="checkbox" checked={profile.profession_risque} onChange={handleChange} />
              Profession à risque
            </label>
            <button className="btn btn-primary" type="submit" disabled={calculation.loading}>
              {calculation.loading ? 'Calcul…' : 'Calculer la prime'}
            </button>
          </form>
        </Card>

        <Card title="Calcul actuariel" className="insurance-calculation-card">
          {calculation.loading && <Skeleton lines={7} />}
          {calculation.error && <ErrorState message={calculation.error} onRetry={() => lastPayload && void runSimulation(lastPayload)} />}
          {!calculation.loading && !calculation.error && !calculation.data && (
            <EmptyState title="Aucun calcul effectué" description="Renseignez le profil pour simuler une prime indicative." />
          )}
          {calculation.data && !calculation.loading && (
            <>
              <div className="insurance-premium-total">
                <span>Prime annuelle</span>
                <strong className="num">{formatMoney(calculation.data.prime_commerciale)}</strong>
              </div>
              <div className="insurance-breakdown">
                <div><span>Prime pure</span><strong className="num">{formatMoney(calculation.data.prime_pure)}</strong></div>
                <div><span>Frais de gestion (15 %)</span><strong className="num">{formatMoney(calculation.data.prime_commerciale * 0.15)}</strong></div>
                <div><span>Marge de sécurité (10 %)</span><strong className="num">{formatMoney(calculation.data.marge_estimee)}</strong></div>
                <div><span>Probabilité de sinistre</span><strong className="num">{formatPct(calculation.data.probabilite_sinistre * 100, 2, false)}</strong></div>
                <div><span>Sévérité estimée</span><strong className="num">{formatMoney(calculation.data.severite_estimee)}</strong></div>
              </div>
              {rankedFeatures.length > 0 && (
                <section className="insurance-explanations">
                  <h3>Facteurs explicatifs (SHAP)</h3>
                  <ShapBars features={rankedFeatures} />
                </section>
              )}
              <p className="insurance-warning">{calculation.data.avertissement}</p>
            </>
          )}
        </Card>
      </div>

      <Card title="Provisionnement actuariel" className="insurance-provision-card">
        {provision.loading && <Skeleton lines={3} />}
        {provision.error && <ErrorState message={provision.error} onRetry={loadProvision} />}
        {provision.data && !provision.loading && (
          <>
            <div className="insurance-provision-stats">
              <div><span>Prime pure totale</span><strong className="num">{formatMoney(provision.data.prime_pure_totale)}</strong></div>
              <div><span>Sinistres déclarés non payés</span><strong className="num">{formatMoney(provision.data.sinistres_declares_non_payes)}</strong></div>
              <div><span>Provision totale</span><strong className="num">{formatMoney(provision.data.provision_totale)}</strong></div>
            </div>
            <p className="insurance-formula">
              Formule pédagogique : provision = primes pures des contrats actifs + sinistres déclarés non payés.
            </p>
            {provision.data.avertissement && <p className="insurance-warning">{provision.data.avertissement}</p>}
          </>
        )}
      </Card>
    </div>
  )
}
