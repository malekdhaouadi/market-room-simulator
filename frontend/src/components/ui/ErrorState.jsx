import { AlertCircle, RotateCw } from 'lucide-react'

export default function ErrorState({
  message = 'Une erreur est survenue.',
  onRetry,
  retryLabel = 'Réessayer',
}) {
  return (
    <div className="state-box state-error" role="alert">
      <AlertCircle size={18} aria-hidden="true" />
      <p>{message}</p>
      {onRetry && (
        <button className="btn btn-ghost" type="button" onClick={onRetry}>
          <RotateCw size={15} aria-hidden="true" />
          {retryLabel}
        </button>
      )}
    </div>
  )
}
