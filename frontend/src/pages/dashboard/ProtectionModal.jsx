import { useState } from 'react'
import { extractError } from '../../api/errors'
import { formatPrice } from '../../utils/format'
import ErrorState from '../../components/ui/ErrorState'
import Modal from '../../components/ui/Modal'

export default function ProtectionModal({ position, onClose, onSave }) {
  const [stopLoss, setStopLoss] = useState(
    position?.stop_loss == null ? '' : String(position.stop_loss),
  )
  const [takeProfit, setTakeProfit] = useState(
    position?.take_profit == null ? '' : String(position.take_profit),
  )
  const [validationError, setValidationError] = useState('')
  const [requestError, setRequestError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submitProtection(event) {
    event?.preventDefault()
    if (!position) return
    setValidationError('')
    setRequestError('')

    const stop = stopLoss.trim() === '' ? null : Number(stopLoss)
    const take = takeProfit.trim() === '' ? null : Number(takeProfit)
    if (stop !== null && (!Number.isFinite(stop) || stop <= 0)) {
      setValidationError('Le stop-loss doit être un nombre positif.')
      return
    }
    if (take !== null && (!Number.isFinite(take) || take <= 0)) {
      setValidationError('Le take-profit doit être un nombre positif.')
      return
    }

    const payload = {}
    if (stop !== null && stop !== position.stop_loss) {
      if (stop >= position.prix_actuel) {
        setValidationError('Pour une position longue, le stop-loss doit être inférieur au prix actuel.')
        return
      }
      payload.stop_loss = stop
    }
    if (take !== null && take !== position.take_profit) {
      if (take <= position.prix_actuel) {
        setValidationError('Pour une position longue, le take-profit doit être supérieur au prix actuel.')
        return
      }
      payload.take_profit = take
    }
    if (!Object.keys(payload).length) {
      setValidationError('Modifiez au moins un seuil de protection.')
      return
    }

    setSaving(true)
    try {
      await onSave(position, payload)
      onClose()
    } catch (error) {
      setRequestError(extractError(error))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open={Boolean(position)}
      title={position ? `Protection — ${position.symbole}` : 'Protection'}
      onClose={onClose}
    >
      {position && (
        <form className="protection-form" onSubmit={submitProtection}>
          <p className="protection-hint">
            Prix actuel : <span className="num">{formatPrice(position.symbole, position.prix_actuel)}</span>.
            Pour une position longue, le stop-loss doit être inférieur et le take-profit supérieur à ce prix.
            Un champ vide conserve le seuil existant.
          </p>
          <label>
            Stop-loss
            <input
              type="number"
              className="num"
              min="0"
              step="any"
              value={stopLoss}
              onChange={(event) => setStopLoss(event.target.value)}
              aria-describedby="stop-loss-help"
            />
            <span className="protection-field-help" id="stop-loss-help">
              En dessous de <span className="num">{formatPrice(position.symbole, position.prix_actuel)}</span>
            </span>
          </label>
          <label>
            Take-profit
            <input
              type="number"
              className="num"
              min="0"
              step="any"
              value={takeProfit}
              onChange={(event) => setTakeProfit(event.target.value)}
              aria-describedby="take-profit-help"
            />
            <span className="protection-field-help" id="take-profit-help">
              Au-dessus de <span className="num">{formatPrice(position.symbole, position.prix_actuel)}</span>
            </span>
          </label>
          {validationError && <p className="protection-validation" role="alert">{validationError}</p>}
          {requestError && (
            <ErrorState message={requestError} onRetry={() => submitProtection()} />
          )}
          <div className="modal-actions">
            <button className="btn btn-ghost" type="button" onClick={onClose}>Annuler</button>
            <button className="btn btn-primary" type="submit" disabled={saving}>
              {saving ? 'Enregistrement…' : 'Enregistrer'}
            </button>
          </div>
        </form>
      )}
    </Modal>
  )
}
