import { useEffect, useState } from 'react'
import { formatTimeParis } from '../../utils/format'

function parisMarketState(date, openingMinute, closingMinute) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris',
    weekday: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(date)
  const value = Object.fromEntries(parts.map(({ type, value: part }) => [type, part]))
  const minute = Number(value.hour) * 60 + Number(value.minute)
  const weekday = !['Sat', 'Sun'].includes(value.weekday)
  return weekday && minute >= openingMinute && minute < closingMinute
}

export default function MarketClock() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  const parisOpen = parisMarketState(now, 9 * 60, 17 * 60 + 30)
  const usOpen = parisMarketState(now, 15 * 60 + 30, 22 * 60)
  return (
    <div className="market-clock">
      <time className="clock-time num" dateTime={now.toISOString()}>{formatTimeParis(now)}</time>
      <span className="market-status" title="Les données de marché sont différées.">
        <i className={`market-dot${parisOpen ? ' is-open' : ''}`} aria-hidden="true" />
        <span>Euronext Paris</span>
      </span>
      <span className="market-status" title="Les données de marché sont différées.">
        <i className={`market-dot${usOpen ? ' is-open' : ''}`} aria-hidden="true" />
        <span>NYSE / Nasdaq</span>
      </span>
    </div>
  )
}
