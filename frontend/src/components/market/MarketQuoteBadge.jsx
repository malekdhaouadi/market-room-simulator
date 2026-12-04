import Badge from '../ui/Badge'

const sources = {
  live: { label: 'En direct', variant: 'info' },
  cache: { label: 'Cache', variant: 'neutre' },
  stale: { label: 'Différé', variant: 'warn' },
}

export default function MarketQuoteBadge({ source }) {
  if (!source) return '—'
  const display = sources[source] || { label: source, variant: 'neutre' }
  return <Badge variant={display.variant}>{display.label}</Badge>
}
