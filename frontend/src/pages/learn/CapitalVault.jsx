/**
 * CapitalVault – six capital paliers with claim flow.
 */
import { useState } from 'react'
import { CheckCircle2, Lock } from 'lucide-react'
import { redeemApport } from '../../api/gamification'
import { extractError } from '../../api/errors'
import CountUp from '../../animations/CountUp'
import SpriteAnimation from '../../animations/SpriteAnimation'
import useRewards from '../../animations/rewards/useRewards'
import { formatMoney } from '../../utils/format'

function PalierCard({ palier, onClaimed }) {
  const { celebrate } = useRewards()
  const [busy, setBusy]   = useState(false)
  const [err, setErr]     = useState(null)

  async function handleClaim() {
    setBusy(true)
    setErr(null)
    try {
      const res = await redeemApport(palier.code)
      celebrate({
        type: 'capital',
        montant: res.montant,
        nouveau_solde: res.nouveau_solde,
        motif: res.message,
      })
      onClaimed()
    } catch (e) {
      setErr(extractError(e))
    } finally {
      setBusy(false)
    }
  }

  const stateClass = palier.reclame
    ? ' is-claimed'
    : palier.eligible
      ? ' is-eligible'
      : ''

  return (
    <div className={`vault-palier${stateClass}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        {palier.reclame ? (
          <CheckCircle2 size={18} color="var(--success)" aria-hidden="true" />
        ) : palier.eligible ? (
          <span className="chest-wiggle">
            <SpriteAnimation sprite="capital-chest" mode="hold" frame={0} size={22} alt="" />
          </span>
        ) : (
          <Lock size={16} aria-hidden="true" style={{ color: 'var(--text-dim)' }} />
        )}
        <span className="vault-label">{palier.libelle}</span>
      </div>

      <div className="vault-montant num">{formatMoney(palier.montant)}</div>
      <div className="vault-detail">{palier.detail}</div>

      {err && <p style={{ fontSize: 12, color: 'var(--danger)' }}>{err}</p>}

      {palier.eligible && !palier.reclame && (
        <button
          type="button"
          className="vault-claim-btn"
          disabled={busy}
          onClick={handleClaim}
        >
          {busy ? 'Réclamation…' : 'Réclamer'}
        </button>
      )}
    </div>
  )
}

export default function CapitalVault({ apports, onClaimed }) {
  if (!apports?.length) return null

  const totalReclame  = apports.filter(p => p.reclame).reduce((s, p) => s + p.montant, 0)
  const totalPossible = apports.reduce((s, p) => s + p.montant, 0)

  return (
    <section className="card">
      <header className="card-header">
        <h2>Capital débloqué</h2>
        <span style={{ fontSize: 13 }}>
          <CountUp to={totalReclame} currency="EUR" />{' '}sur{' '}
          <span className="num">{formatMoney(totalPossible)}</span>
        </span>
      </header>
      <div className="vault-grid">
        {apports.map(p => (
          <PalierCard key={p.code} palier={p} onClaimed={onClaimed} />
        ))}
      </div>
    </section>
  )
}
