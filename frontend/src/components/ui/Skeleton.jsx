export default function Skeleton({ lines = 1, className = '' }) {
  return (
    <div className={`skeleton-stack ${className}`.trim()} aria-label="Chargement" aria-busy="true">
      {Array.from({ length: lines }, (_, index) => (
        <span key={index} className="skeleton-line" />
      ))}
    </div>
  )
}
