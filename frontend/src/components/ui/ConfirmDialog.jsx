import Modal from './Modal'

export default function ConfirmDialog({
  open,
  title = 'Confirmer cette action',
  message,
  confirmLabel = 'Confirmer',
  confirmDisabled = false,
  onConfirm,
  onCancel,
  destructive = false,
}) {
  return (
    <Modal open={open} title={title} onClose={onCancel}>
      <div className="confirm-content">
        <p>{message}</p>
        <div className="modal-actions">
          <button className="btn btn-ghost" type="button" onClick={onCancel}>Annuler</button>
          <button
            className={`btn ${destructive ? 'btn-danger' : 'btn-primary'}`}
            type="button"
            disabled={confirmDisabled}
            onClick={onConfirm}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </Modal>
  )
}
