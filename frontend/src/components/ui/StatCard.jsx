import Pnl from './Pnl'

function isZeroValue(value) {
  if (typeof value === 'number') return value === 0
  if (typeof value !== 'string') return false
  const normalized = value.replace(/[^\d,.-]/g, '')
  const numberText = normalized.includes(',')
    ? normalized.replace(/\./g, '').replace(',', '.')
    : normalized
  return numberText !== '' && Number(numberText) === 0
}

export default function StatCard({
  label,
  value,
  variation,
  variationLabel,
  variationPercent = false,
  description,
  hero = false,
}) {
  const zeroValue = isZeroValue(value)
  return (
    <section className={`stat-card${hero ? ' hero' : ''}`}>
      <span className="stat-label">{label}</span>
      <strong className={`stat-value num${zeroValue ? ' is-zero' : ''}`}>{value}</strong>
      {variation !== undefined && (
        <Pnl value={variation} label={variationLabel} percent={variationPercent} />
      )}
      {description && <span className="stat-description">{description}</span>}
    </section>
  )
}
