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
  type_assurance: '',
  duree_mois: 12,
  franchise: 0,
  // Auto (freMTPL2) : vide = valeur médiane du portefeuille
  bonus_malus: '',
  puissance_vehicule: '',
  age_vehicule: '',
  carburant: '',
  zone: '',
  region: '',
  // Habitation (France Assureurs)
  type_logement: '',
  // Vie (temporaire décès)
  capital_deces: '',
}

// Codes région de freMTPL2 (anciennes régions françaises)
const regions = {
  R11: 'Île-de-France', R21: 'Champagne-Ardenne', R22: 'Picardie', R23: 'Haute-Normandie',
  R24: 'Centre', R25: 'Basse-Normandie', R26: 'Bourgogne', R31: 'Nord-Pas-de-Calais',
  R41: 'Lorraine', R42: 'Alsace', R43: 'Franche-Comté', R52: 'Pays de la Loire',
  R53: 'Bretagne', R54: 'Poitou-Charentes', R72: 'Aquitaine', R73: 'Midi-Pyrénées',
  R74: 'Limousin', R82: 'Rhône-Alpes', R83: 'Auvergne', R91: 'Languedoc-Roussillon',
  R93: "Provence-Alpes-Côte d'Azur", R94: 'Corse',
}

const numericFields = ['age', 'duree_mois', 'franchise', 'bonus_malus', 'puissance_vehicule', 'age_vehicule', 'capital_deces']

function ShapBars({ features }) {
  const sorted = [...features].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
  const maximum = Math.max(...sorted.map((feature) => Math.abs(feature.contribution)), 0)
  return (
    <div className="insurance-shap">
      {sorted.map((feature) => (
        <div className="insurance-shap-row" key={feature.variable}>
          <div className="insurance-shap-label">
            <span>{feature.variable}</span>
            <span className="num">{typeof feature.valeur === 'number' ? formatNumber(feature.valeur, 0) : (regions[feature.valeur] || feature.valeur)}</span>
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
    // Champs vides non envoyés : le serveur applique la valeur médiane (auto)
    const payload = Object.fromEntries(
      Object.entries(profile)
        .filter(([, value]) => value !== '')
        .map(([key, value]) => [key, numericFields.includes(key) ? Number(value) : value]),
    )
    void runSimulation(payload)
  }

  return (
    <div className="insurance-page">
      <LevelBanner minNiveau="INTERMEDIAIRE" userNiveau={user?.niveau ?? 'DEBUTANT'} />
      <div className="insurance-main-grid">
        <Card title="Profil de simulation" className="insurance-profile-card">
          <form className="insurance-form" onSubmit={submitSimulation}>
            <label>Type d’assurance
              <select name="type_assurance" required value={profile.type_assurance} onChange={handleChange}>
                <option value="" disabled>Choisir</option>
                <option value="AUTO">Auto (responsabilité civile)</option>
                <option value="HABITATION">Habitation</option>
                <option value="VIE">Vie (temporaire décès)</option>
              </select>
            </label>
            <label>{profile.type_assurance === 'AUTO' ? 'Âge du conducteur' : 'Âge'}
              <input name="age" type="number" min="18" max="100" required value={profile.age} onChange={handleChange} />
            </label>

            {profile.type_assurance === 'AUTO' && (
              <>
                <label>Bonus-malus (50 = bonus max, 100 = neutre)
                  <input name="bonus_malus" type="number" min="50" max="150" placeholder="50" value={profile.bonus_malus} onChange={handleChange} />
                </label>
                <label>Puissance fiscale du véhicule
                  <input name="puissance_vehicule" type="number" min="4" max="12" placeholder="6" value={profile.puissance_vehicule} onChange={handleChange} />
                </label>
                <label>Âge du véhicule (années)
                  <input name="age_vehicule" type="number" min="0" max="20" placeholder="6" value={profile.age_vehicule} onChange={handleChange} />
                </label>
                <label>Carburant
                  <select name="carburant" value={profile.carburant} onChange={handleChange}>
                    <option value="">Essence (par défaut)</option>
                    <option value="Regular">Essence</option>
                    <option value="Diesel">Diesel</option>
                  </select>
                </label>
                <label>Zone d’habitation
                  <select name="zone" value={profile.zone} onChange={handleChange}>
                    <option value="">C (par défaut)</option>
                    <option value="A">A : rural</option>
                    <option value="B">B</option>
                    <option value="C">C</option>
                    <option value="D">D</option>
                    <option value="E">E</option>
                    <option value="F">F : très urbain</option>
                  </select>
                </label>
                <label>Région
                  <select name="region" value={profile.region} onChange={handleChange}>
                    <option value="">Centre (par défaut)</option>
                    {Object.entries(regions).map(([code, nom]) => <option key={code} value={code}>{nom}</option>)}
                  </select>
                </label>
              </>
            )}

            {profile.type_assurance === 'HABITATION' && (
              <label>Type de logement
                <select name="type_logement" value={profile.type_logement} onChange={handleChange}>
                  <option value="">Non précisé (moyenne du marché)</option>
                  <option value="MAISON">Maison individuelle</option>
                  <option value="APPARTEMENT">Appartement</option>
                </select>
              </label>
            )}

            {profile.type_assurance === 'VIE' && (
              <>
                <label>Capital décès (€)
                  <input name="capital_deces" type="number" min="1000" max="5000000" step="1000" required value={profile.capital_deces} onChange={handleChange} />
                </label>
                <label>Durée de la couverture (mois)
                  <input name="duree_mois" type="number" min="1" max="120" required value={profile.duree_mois} onChange={handleChange} />
                </label>
              </>
            )}

            {profile.type_assurance !== 'VIE' && (
              <label>Franchise (€)
                <input name="franchise" type="number" min="0" max="10000" step="50" required value={profile.franchise} onChange={handleChange} />
              </label>
            )}
            <p className="insurance-formula">
              Le sexe, la situation familiale et le revenu n’entrent pas dans le tarif :
              le sexe est interdit en tarification dans l’UE depuis le 21/12/2012.
            </p>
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
                <div><span>{calculation.data.type_assurance === 'VIE' ? 'Probabilité de décès pendant le contrat' : 'Probabilité d’au moins un sinistre dans l’année'}</span><strong className="num">{formatPct(calculation.data.probabilite_sinistre * 100, 2, false)}</strong></div>
                <div><span>{calculation.data.type_assurance === 'VIE' ? 'Capital versé au décès' : 'Coût moyen d’un sinistre'}</span><strong className="num">{formatMoney(calculation.data.severite_estimee)}</strong></div>
              </div>
              {calculation.data.modele && <p className="insurance-formula">Modèle : {calculation.data.modele}</p>}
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
