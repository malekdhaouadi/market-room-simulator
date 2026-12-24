const locale = 'fr-FR'
const parisTimeZone = 'Europe/Paris'
const indexSymbols = new Set(['^FCHI', '^STOXX50E', '^GDAXI', '^FTSE'])
const forexDigits = new Map([
  ['EURUSD=X', 4],
  ['EURGBP=X', 4],
  ['EURJPY=X', 2],
])

export function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value))
}

export function formatMoney(value, currency = 'EUR') {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value))
}

export function formatPct(value, digits = 2, withSign = true) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
  const amount = Number(value)
  const formatted = new Intl.NumberFormat(locale, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Math.abs(amount))
  const sign = amount < 0 ? '−' : withSign && amount > 0 ? '+' : ''
  return `${sign}${formatted} %`
}

export function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat(locale, {
    timeZone: parisTimeZone,
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(date)
}

export function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat(locale, {
    timeZone: parisTimeZone,
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).format(date)
}

export function formatTimeParis(value = new Date()) {
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat(locale, {
    timeZone: parisTimeZone,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).format(date)
}

export function currencyOf(symbole = '') {
  if (forexDigits.has(symbole) || indexSymbols.has(symbole)) return null
  if (symbole === '^FTSE') return 'GBP'
  return symbole.endsWith('.PA') || symbole.endsWith('.AS') ? 'EUR' : 'USD'
}

export function priceUnit(symbole = '') {
  if (indexSymbols.has(symbole)) return 'Points'
  if (forexDigits.has(symbole)) return 'Taux de change'
  return currencyOf(symbole)
}

export function formatPrice(symbole, value) {
  if (indexSymbols.has(symbole)) return `${formatNumber(value, 2)} pts`
  if (forexDigits.has(symbole)) return formatNumber(value, forexDigits.get(symbole))
  return formatMoney(value, currencyOf(symbole))
}
