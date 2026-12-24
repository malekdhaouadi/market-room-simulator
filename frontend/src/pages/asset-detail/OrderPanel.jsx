import { useCallback, useMemo, useState } from 'react'
import * as ordersApi from '../../api/orders'
import { extractError } from '../../api/errors'
import Card from '../../components/ui/Card'
import ErrorState from '../../components/ui/ErrorState'
import Modal from '../../components/ui/Modal'
import Skeleton from '../../components/ui/Skeleton'
import Segmented from '../../components/ui/Segmented'
import useToast from '../../components/ui/useToast'
import { formatMoney, formatPct, formatPrice, priceUnit } from '../../utils/format'

const orderTypes = [
  { value: 'MARCHE', label: 'MARCHÉ' },
  { value: 'LIMITE', label: 'LIMITE' },
]

function positiveNumber(value) {
  return value !== '' && Number.isFinite(Number(value)) && Number(value) > 0
}

function RiskDetails({ detail }) {
  return (
    <div className="risk-details">
      <p>{detail.risk_warning || detail.message}</p>
      <dl>
        <div>
          <dt>Montant total</dt>
          <dd className="num">{formatMoney(detail.montant_total, 'EUR')}</dd>
        </div>
        <div>
          <dt>Solde disponible</dt>
          <dd className="num">{formatMoney(detail.solde, 'EUR')}</dd>
        </div>
        <div>
          <dt>Seuil conseillé</dt>
          <dd className="num">{formatPct(detail.seuil_pct, 1, false)}</dd>
        </div>
      </dl>
    </div>
  )
}

export default function OrderPanel({
  symbole,
  quote,
  portfolioResource,
  onRefreshPortfolio,
  onOrderSuccess,
}) {
  const { showToast } = useToast()
  const [type, setType] = useState('MARCHE')
  const [quantite, setQuantite] = useState('')
  const [prixLimite, setPrixLimite] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [orderError, setOrderError] = useState('')
  const [riskConfirmation, setRiskConfirmation] = useState(null)

  const unitPrice = type === 'LIMITE' ? Number(prixLimite) : Number(quote?.prix)
  const quantityValue = Number(quantite)
  const estimate = useMemo(() => {
    if (!positiveNumber(quantite) || !Number.isFinite(unitPrice) || unitPrice <= 0) return null
    // Montant converti en euros : prix dans la devise de cotation / taux EUR (correction 1A)
    const taux = Number(quote?.taux_eur) > 0 ? Number(quote.taux_eur) : 1
    const montant = (quantityValue * unitPrice) / taux
    return { montant, frais: montant * 0.001 }
  }, [quantite, quantityValue, unitPrice, quote?.taux_eur])

  const closeRiskModal = useCallback(() => {
    if (!submitting) setRiskConfirmation(null)
  }, [submitting])

  async function submitOrder(payload) {
    setSubmitting(true)
    setOrderError('')
    try {
      const result = await ordersApi.create(payload)
      setRiskConfirmation(null)
      if (result.statut === 'EN_ATTENTE') {
        showToast(
          result.type === 'MARCHE'
            ? (result.risk_warning || 'Marché fermé : ordre enregistré en attente de la réouverture.')
            : 'Ordre limite enregistré, en attente.',
          'success',
        )
      } else {
        showToast(
          <>
            Ordre exécuté au prix <span className="num">{formatPrice(symbole, result.prix_execution)}</span>
            {' — frais '}
            <span className="num">{formatMoney(result.frais, 'EUR')}</span>
          </>,
          'success',
        )
      }
      await onOrderSuccess()
    } catch (error) {
      if (error.response?.status === 409) {
        const detail = error.response.data?.detail || {}
        setRiskConfirmation({ detail, payload })
      } else {
        setOrderError(extractError(error))
      }
    } finally {
      setSubmitting(false)
    }
  }

  function submitForSide(sens) {
    setOrderError('')
    if (!positiveNumber(quantite)) {
      setOrderError('La quantité doit être un nombre supérieur à zéro.')
      return
    }
    if (type === 'LIMITE' && !positiveNumber(prixLimite)) {
      setOrderError('Le prix limite doit être un nombre supérieur à zéro.')
      return
    }
    if (!quote?.prix) {
      setOrderError('La cotation actuelle est nécessaire pour passer un ordre.')
      return
    }

    void submitOrder({
      symbole,
      sens,
      quantite: Number(quantite),
      type,
      prix_limite: type === 'LIMITE' ? Number(prixLimite) : null,
      confirm_risky: false,
    })
  }

  function handleSubmit(event) {
    event.preventDefault()
    submitForSide('ACHAT')
  }

  function confirmRisk() {
    if (!riskConfirmation) return
    void submitOrder({ ...riskConfirmation.payload, confirm_risky: true })
  }

  return (
    <>
      <Card title="Passer un ordre">
        <form className="order-form" onSubmit={handleSubmit}>
          <div className="order-field">
            <span className="field-label">Type d’ordre</span>
            <Segmented options={orderTypes} value={type} onChange={setType} label="Type d’ordre" />
          </div>
          <label className="order-field">
            <span className="field-label">Quantité</span>
            <input
              type="number"
              min="1"
              step="1"
              value={quantite}
              onChange={(event) => setQuantite(event.target.value)}
              required
            />
          </label>
          {type === 'LIMITE' && (
            <label className="order-field">
              <span className="field-label">Prix limite ({priceUnit(symbole)})</span>
              <input
                type="number"
                min="0"
                step="any"
                value={prixLimite}
                onChange={(event) => setPrixLimite(event.target.value)}
                required
              />
            </label>
          )}

          <div className="order-estimate">
            <div><span>Solde disponible</span>
              {portfolioResource.loading && <Skeleton className="balance-skeleton" />}
              {!portfolioResource.loading && portfolioResource.error && (
                <button className="balance-retry" type="button" onClick={onRefreshPortfolio}>Réessayer</button>
              )}
              {!portfolioResource.loading && portfolioResource.data && (
                <strong className="num">{formatMoney(portfolioResource.data.solde, 'EUR')}</strong>
              )}
            </div>
            {!portfolioResource.loading && portfolioResource.error && (
              <ErrorState message={portfolioResource.error} onRetry={onRefreshPortfolio} />
            )}
            <div>
              <span>Montant estimé</span>
              <strong className="num">{estimate ? formatMoney(estimate.montant, 'EUR') : '—'}</strong>
            </div>
            <div>
              <span>Frais estimés ({formatPct(0.1, 1, false)})</span>
              <strong className="num">{estimate ? formatMoney(estimate.frais, 'EUR') : '—'}</strong>
            </div>
          </div>

          {orderError && <p className="order-error" role="alert">{orderError}</p>}
          <div className="order-actions">
            <button
              className="btn btn-primary order-submit"
              type="submit"
              disabled={submitting}
            >
              {submitting ? 'Envoi en cours…' : 'Acheter'}
            </button>
            <button
              className="btn btn-ghost order-submit is-sell"
              type="button"
              disabled={submitting}
              onClick={() => submitForSide('VENTE')}
            >
              {submitting ? 'Envoi en cours…' : 'Vendre'}
            </button>
          </div>
        </form>
      </Card>

      <Modal
        open={Boolean(riskConfirmation)}
        title="Transaction risquée"
        onClose={closeRiskModal}
      >
        {riskConfirmation && (
          <div className="confirm-content">
            <RiskDetails detail={riskConfirmation.detail} />
            <div className="modal-actions">
              <button
                className="btn btn-ghost"
                type="button"
                disabled={submitting}
                onClick={closeRiskModal}
              >
                Annuler
              </button>
              <button
                className="btn btn-primary"
                type="button"
                disabled={submitting}
                onClick={confirmRisk}
              >
                {submitting ? 'Envoi en cours…' : 'Confirmer quand même'}
              </button>
            </div>
          </div>
        )}
      </Modal>
    </>
  )
}
