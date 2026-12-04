import { ArrowDownRight, ArrowUpRight } from 'lucide-react'
import { formatMoney, formatNumber, formatPct } from '../../utils/format'

export default function Pnl({ value, label, percent = false, currency, digits = 2 }) {
  const numeric = value === null || value === undefined || value === '' ? Number.NaN : Number(value)
  if (!Number.isFinite(numeric)) return <span className="pnl">{label || '—'}</span>
  const positive = numeric > 0
  const negative = numeric < 0
  const Icon = positive ? ArrowUpRight : negative ? ArrowDownRight : null
  const formatted = percent
    ? formatPct(numeric, digits)
    : `${positive ? '+' : negative ? '−' : ''}${currency
      ? formatMoney(Math.abs(numeric), currency)
      : formatNumber(Math.abs(numeric), digits)}`
  return (
    <span className={`pnl ${positive ? 'pnl-gain' : negative ? 'pnl-loss' : 'pnl-neutral'}`}>
      {Icon && <Icon size={18} aria-hidden="true" />}
      <span className="num">{formatted}</span>
      {label && <span className="pnl-label">{label}</span>}
    </span>
  )
}
